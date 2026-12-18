#!/usr/bin/env python3
"""Recursively search files (text and binary strings) for flag-shaped tokens.

Default pattern finds tokens like flag{...}, CTF{...}, shaastra{...}, etc.
Exit code: 0 if at least one match, 1 if none (grep-like).

Examples:
  python scripts/flagfinder.py ./challenge_files
  python scripts/flagfinder.py --pattern "shaastra\\{[^}]+\\}" dump.bin
  python scripts/flagfinder.py --strings-only capture.pcap
"""
import argparse
import os
import re
import sys

DEFAULT_PATTERN = r'[A-Za-z0-9_]{1,24}\{[^{}\r\n]{1,200}\}'
SKIP_DIRS = {'.git', '__pycache__', 'node_modules', '.venv', 'venv', '.mypy_cache'}
STRING_RE = re.compile(rb'[\x20-\x7e]{4,}')


def is_binary(data: bytes) -> bool:
    return b'\x00' in data[:8192]


def iter_files(paths, max_size):
    for p in paths:
        if os.path.isfile(p):
            yield p
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for name in sorted(files):
                    yield os.path.join(root, name)
        else:
            print(f'warning: not found: {p}', file=sys.stderr)


def scan_text(text, patterns):
    """Yield (match, position)."""
    for pat in patterns:
        for m in pat.finditer(text):
            yield m.group(0), m.start()


def main(argv=None) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('paths', nargs='+', help='files or directories to scan')
    ap.add_argument('-p', '--pattern', action='append',
                    help='regex to search for (repeatable; replaces the default)')
    ap.add_argument('--case-sensitive', action='store_true', help='disable case-insensitive default')
    ap.add_argument('--max-size', type=float, default=100.0, metavar='MB',
                    help='skip files larger than this (default 100 MB)')
    ap.add_argument('--strings-only', action='store_true',
                    help='always scan extracted printable strings (even for text files)')
    ap.add_argument('--exclude', action='append', default=[], metavar='GLOB',
                    help='skip file names matching this fnmatch pattern (repeatable)')
    ap.add_argument('--no-strings', action='store_true',
                    help='do not scan extracted strings inside binary files')
    ap.add_argument('--context', type=int, default=0, metavar='N',
                    help='print N chars of context around each match')
    args = ap.parse_args(argv)

    import fnmatch

    flags = 0 if args.case_sensitive else re.IGNORECASE
    raw_patterns = args.pattern or [DEFAULT_PATTERN]
    patterns = []
    for p in raw_patterns:
        try:
            patterns.append(re.compile(p, flags))
        except re.error as exc:
            print(f'error: bad pattern {p!r}: {exc}', file=sys.stderr)
            return 2

    max_bytes = int(args.max_size * 1024 * 1024)
    total_files = 0
    total_matches = 0
    seen_global = set()

    for path in iter_files(args.paths, max_bytes):
        if any(fnmatch.fnmatch(os.path.basename(path), g) for g in args.exclude):
            continue
        try:
            size = os.path.getsize(path)
        except OSError:
            continue
        if size > max_bytes or size == 0:
            continue
        try:
            with open(path, 'rb') as fh:
                data = fh.read()
        except OSError as exc:
            print(f'warning: cannot read {path}: {exc}', file=sys.stderr)
            continue
        total_files += 1

        binary = is_binary(data)
        found_here = False

        if not binary and not args.strings_only:
            text = data.decode('latin-1')
            for match, pos in scan_text(text, patterns):
                line = text.count('\n', 0, pos) + 1
                key = (path, match)
                if key in seen_global:
                    continue
                seen_global.add(key)
                found_here = True
                total_matches += 1
                if args.context:
                    lo = max(0, pos - args.context)
                    hi = min(len(text), pos + len(match) + args.context)
                    ctx = text[lo:hi].replace('\n', '\\n')
                    print(f'{path}:{line}: {match}   | {ctx}')
                else:
                    print(f'{path}:{line}: {match}')
        elif not args.no_strings:
            for sm in STRING_RE.finditer(data):
                s = sm.group(0).decode('latin-1')
                for match, pos in scan_text(s, patterns):
                    key = (path, match)
                    if key in seen_global:
                        continue
                    seen_global.add(key)
                    found_here = True
                    total_matches += 1
                    print(f'{path}@str+{sm.start() + pos}: {match}')

    if total_matches:
        print(f'[{total_matches} match(es) in {total_files} file(s)]', file=sys.stderr)
        return 0
    print(f'[no matches in {total_files} file(s)]', file=sys.stderr)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())

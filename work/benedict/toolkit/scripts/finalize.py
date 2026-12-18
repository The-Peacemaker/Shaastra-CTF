#!/usr/bin/env python3
"""End-of-event submission helper.

Without --yes: dry run. Shows what would be committed/pushed and checks the repo.
With --yes:
  1. commits all remaining work,
  2. removes the .ctf-event-active guard marker and commits that,
  3. pushes everything to origin,
  4. makes The-Peacemaker/Shaastra-CTF public,
  5. prints the repository URL and last commit details.

Run this ONLY after the CTF has ended and you are ready to submit the repo link.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO = 'The-Peacemaker/Shaastra-CTF'
MARKER = '.ctf-event-active'
BIG_FILE_LIMIT_MB = 95  # GitHub hard limit is 100 MB per file


def run(cmd, check=True, capture=True):
    print('+ ' + ' '.join(cmd))
    res = subprocess.run(cmd, text=True, capture_output=capture)
    if res.returncode != 0:
        if res.stdout:
            print(res.stdout.rstrip())
        if res.stderr:
            print(res.stderr.rstrip(), file=sys.stderr)
        if check:
            raise SystemExit(f'command failed with exit code {res.returncode}: {" ".join(cmd)}')
    return res


def staged_changes() -> bool:
    res = subprocess.run(['git', 'diff', '--cached', '--quiet'], capture_output=True)
    return res.returncode != 0


def dirty_worktree() -> bool:
    res = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
    return bool(res.stdout.strip())


def find_big_files(root: Path):
    big = []
    limit = BIG_FILE_LIMIT_MB * 1024 * 1024
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', '.venv', 'venv')]
        for name in filenames:
            p = Path(dirpath) / name
            try:
                size = p.stat().st_size
            except OSError:
                continue
            if size > limit:
                big.append((p, size))
    return big


def gh_visibility():
    res = subprocess.run(['gh', 'repo', 'view', REPO, '--json', 'isPrivate,url'],
                         capture_output=True, text=True)
    if res.returncode != 0:
        return None
    try:
        import json
        return json.loads(res.stdout)
    except Exception:  # noqa: BLE001
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--yes', action='store_true', help='actually push and make the repo public')
    ap.add_argument('--message', default='Final submission: Shaastra CTF work')
    args = ap.parse_args(argv)

    root = Path(__file__).resolve().parent.parent
    os.chdir(root)
    if not Path('.git').exists():
        raise SystemExit('error: not a git repository')

    print(f'workspace : {root}')
    vis = gh_visibility()
    if vis is None:
        print('github   : could not query (gh not authenticated?)')
    else:
        state = 'PRIVATE' if vis.get('isPrivate') else 'PUBLIC'
        print(f'github   : {vis.get("url")} [{state}]')
    print(f'worktree : {"dirty (uncommitted changes)" if dirty_worktree() else "clean"}')
    print(f'marker   : {"present (guard active)" if Path(MARKER).exists() else "absent"}')

    big = find_big_files(root)
    if big:
        print(f'\nWARNING: {len(big)} file(s) over {BIG_FILE_LIMIT_MB} MB (GitHub rejects >100 MB):')
        for p, size in big[:15]:
            print(f'  {size / 1024 / 1024:8.1f} MB  {p.relative_to(root)}')
    else:
        print(f'file size: no file over {BIG_FILE_LIMIT_MB} MB')

    if not args.yes:
        print('\nDRY RUN. With --yes this script will:')
        print('  1. git add -A && git commit (if there are changes)')
        print(f'  2. git rm {MARKER} && git commit (disables the "do not push while public" guard)')
        print('  3. git push -u origin HEAD')
        print(f'  4. gh repo edit {REPO} --visibility public --accept-visibility-change-consequences')
        print('  5. print the final URL')
        print('\nRe-run with --yes when the event is over and you are ready to submit.')
        return 0

    if big:
        raise SystemExit('abort: shrink or remove files over the size limit first')

    # 1. commit remaining work
    run(['git', 'add', '-A'])
    if staged_changes():
        run(['git', 'commit', '-m', args.message])
    else:
        print('nothing new to commit')

    # 2. remove the guard marker and commit it
    if Path(MARKER).exists():
        run(['git', 'rm', '-f', '--quiet', '--ignore-unmatch', MARKER], check=False)
        if Path(MARKER).exists():
            Path(MARKER).unlink()
        run(['git', 'add', '-A'])
        if staged_changes():
            run(['git', 'commit', '-m', 'End of event: remove guard marker'])

    # 3. push
    branch = subprocess.run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'],
                            capture_output=True, text=True).stdout.strip() or 'main'
    run(['git', 'push', '-u', 'origin', branch])

    # 4. make public
    run(['gh', 'repo', 'edit', REPO, '--visibility', 'public',
         '--accept-visibility-change-consequences'])

    # 5. report
    info = gh_visibility() or {}
    log = subprocess.run(['git', 'log', '-1', '--format=%H%n%ci%n%s'],
                         capture_output=True, text=True).stdout.strip().splitlines()
    print('\n== DONE ==')
    print(f'repo   : {info.get("url", "https://github.com/" + REPO)}')
    print(f'private: {info.get("isPrivate")}')
    if log:
        print(f'commit : {log[0]}')
        print(f'date   : {log[1] if len(log) > 1 else "?"}')
        print(f'subject: {log[2] if len(log) > 2 else "?"}')
    print('\nSend the repo link to the organisers before the Google Form closes.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

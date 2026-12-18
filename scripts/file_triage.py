#!/usr/bin/env python3
"""First-look triage for any challenge file (binaries, images, archives, dumps).

Reports size, hashes, magic type, Shannon entropy, embedded file signatures,
archive listings, and the longest printable strings.

Examples:
  python scripts/file_triage.py mystery.bin
  python scripts/file_triage.py image.png --strings 30
  python scripts/file_triage.py dump.pcap --strings 0
"""
import argparse
import hashlib
import io
import math
import os
import sys
import tarfile
import zipfile
from collections import Counter

# (signature bytes, offset, label)
SIGNATURES = [
    (b'\x89PNG\r\n\x1a\n', 0, 'PNG image'),
    (b'\xff\xd8\xff', 0, 'JPEG image'),
    (b'GIF87a', 0, 'GIF image'),
    (b'GIF89a', 0, 'GIF image'),
    (b'%PDF-', 0, 'PDF document'),
    (b'PK\x03\x04', 0, 'ZIP archive'),
    (b'PK\x05\x06', 0, 'ZIP archive (empty)'),
    (b'\x1f\x8b\x08', 0, 'gzip stream'),
    (b'BZh', 0, 'bzip2 archive'),
    (b'\xfd7zXZ\x00', 0, 'xz archive'),
    (b'7z\xbc\xaf\x27\x1c', 0, '7z archive'),
    (b'Rar!\x1a\x07', 0, 'RAR archive'),
    (b'\x7fELF', 0, 'ELF binary'),
    (b'MZ', 0, 'PE/Windows executable'),
    (b'SQLite format 3\x00', 0, 'SQLite database'),
    (b'\xd4\xc3\xb2\xa1', 0, 'PCAP (little-endian)'),
    (b'\xa1\xb2\xc3\xd4', 0, 'PCAP (big-endian)'),
    (b'\x0a\x0d\x0d\x0a', 0, 'PCAP-NG'),
    (b'RIFF', 0, 'RIFF (WAV/AVI)'),
    (b'OggS', 0, 'OGG container'),
    (b'ID3', 0, 'MP3 (ID3)'),
    (b'fLaC', 0, 'FLAC audio'),
    (b'\x1a\x45\xdf\xa3', 0, 'Matroska/WebM'),
    (b'II*\x00', 0, 'TIFF (little-endian)'),
    (b'MM\x00*', 0, 'TIFF (big-endian)'),
    (b'BM', 0, 'BMP image'),
    (b'\xca\xfe\xba\xbe', 0, 'Mach-O fat / Java class'),
    (b'\xcf\xfa\xed\xfe', 0, 'Mach-O 64'),
    (b'\x00asm', 0, 'WebAssembly'),
    (b'wOFF', 0, 'WOFF font'),
    (b'wOF2', 0, 'WOFF2 font'),
    (b'\x28\xb5\x2f\xfd', 0, 'Zstandard frame'),
    (b'LZIP', 0, 'lzip archive'),
    (b'\x04\x22\x4d\x18', 0, 'LZ4 frame'),
    (b'dex\n', 0, 'Android DEX'),
    (b'\x00\x00\x00\x0cjP  \r\n\x87\n', 0, 'JPEG 2000'),
    (b'\x38\x42\x50\x53', 0, 'Adobe Photoshop (PSD)'),
    (b'-----BEGIN', 0, 'PEM text'),
]

# Strong signatures worth searching at ANY offset (embedded / appended data).
EMBEDDED_SIGNATURES = [
    (b'\x89PNG\r\n\x1a\n', 'PNG'),
    (b'\xff\xd8\xff\xe0', 'JPEG/JFIF'),
    (b'\xff\xd8\xff\xe1', 'JPEG/EXIF'),
    (b'%PDF-', 'PDF'),
    (b'PK\x03\x04', 'ZIP'),
    (b'\x1f\x8b\x08', 'gzip'),
    (b'7z\xbc\xaf\x27\x1c', '7z'),
    (b'Rar!\x1a\x07', 'RAR'),
    (b'\x7fELF', 'ELF'),
    (b'SQLite format 3\x00', 'SQLite'),
    (b'\xd4\xc3\xb2\xa1', 'PCAP'),
    (b'\xfd7zXZ\x00', 'xz'),
    (b'BZh9', 'bzip2'),
    (b'\x28\xb5\x2f\xfd', 'zstd'),
    (b'OggS', 'OGG'),
    (b'RIFF', 'RIFF'),
]


def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def printable_ratio(data: bytes) -> float:
    if not data:
        return 0.0
    sample = data[:65536]
    good = sum(1 for b in sample if 32 <= b < 127 or b in (9, 10, 13))
    return good / len(sample)


def detect(data: bytes):
    labels = []
    for sig, off, label in SIGNATURES:
        if len(data) >= off + len(sig) and data[off:off + len(sig)] == sig:
            labels.append(label)
    if len(data) >= 262 and data[257:262] == b'ustar':
        labels.append('tar archive')
    return labels


def find_embedded(data: bytes, max_hits: int = 20):
    hits = []
    seen = set()
    for sig, label in EMBEDDED_SIGNATURES:
        start = 0
        while len(hits) < max_hits:
            idx = data.find(sig, start)
            if idx < 0:
                break
            if idx != 0 and (idx, label) not in seen:
                seen.add((idx, label))
                hits.append((idx, label))
            start = idx + 1
    hits.sort()
    return hits[:max_hits]


def extract_strings(data: bytes, min_len: int = 5, limit: int = 20000):
    import re
    pat = re.compile(rb'[\x20-\x7e]{%d,}' % min_len)
    out = []
    for m in pat.finditer(data):
        out.append((m.group(0), m.start()))
        if len(out) >= limit:
            break
    return out


def list_zip(path: str, limit: int = 50):
    try:
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
            print(f'zip entries ({len(infos)}):')
            for info in infos[:limit]:
                enc = ' [encrypted]' if info.flag_bits & 0x1 else ''
                print(f'  {info.filename}  {info.file_size} -> {info.compress_size}{enc}')
            if len(infos) > limit:
                print(f'  ... {len(infos) - limit} more')
    except Exception as exc:  # noqa: BLE001
        print(f'zip listing failed: {exc}')


def list_tar(path: str, limit: int = 50):
    try:
        with tarfile.open(path) as tf:
            members = tf.getmembers()
            print(f'tar entries ({len(members)}):')
            for m in members[:limit]:
                print(f'  {m.name}  {m.size}')
            if len(members) > limit:
                print(f'  ... {len(members) - limit} more')
    except Exception as exc:  # noqa: BLE001
        print(f'tar listing failed: {exc}')


def triage(path: str, args) -> None:
    try:
        size = os.path.getsize(path)
    except OSError as exc:
        print(f'{path}: {exc}', file=sys.stderr)
        return
    max_bytes = int(args.max_size * 1024 * 1024)
    with open(path, 'rb') as fh:
        data = fh.read(max_bytes)
    truncated = size > len(data)

    print(f'=== {path} ===')
    print(f'size    : {size} bytes' + (f' (read first {len(data)})' if truncated else ''))
    print(f'md5     : {hashlib.md5(data).hexdigest()}')
    print(f'sha1    : {hashlib.sha1(data).hexdigest()}')
    print(f'sha256  : {hashlib.sha256(data).hexdigest()}')

    labels = detect(data)
    if not labels:
        labels = ['printable text' if printable_ratio(data) > 0.9 else 'unknown/binary data']
    print(f'magic   : {", ".join(labels)}')

    ent = entropy(data)
    if ent >= 7.5:
        note = 'high (compressed/encrypted/packed)'
    elif ent >= 6.0:
        note = 'medium'
    else:
        note = 'low (structured/text)'
    print(f'entropy : {ent:.3f} / 8.000  ({note})')

    hits = find_embedded(data)
    if hits:
        shown = ', '.join(f'{label}@0x{off:x} ({off})' for off, label in hits)
        print(f'embedded: {shown}')

    lower_labels = ' '.join(labels)
    if 'ZIP' in lower_labels and not args.no_archives:
        list_zip(path)
    if 'tar' in lower_labels and not args.no_archives:
        list_tar(path)

    if args.strings > 0:
        strings = extract_strings(data, min_len=args.min_str_len)
        strings.sort(key=lambda t: (-len(t[0]), t[1]))
        print(f'strings (top {min(args.strings, len(strings))} of {len(strings)} by length, min {args.min_str_len}):')
        for s, _ in strings[:args.strings]:
            text = s.decode('ascii', 'replace')
            if len(text) > 160:
                text = text[:157] + '...'
            marker = '[*] ' if ('{' in text or 'flag' in text.lower()) else '    '
            print(f'  {marker}{text}')


def main(argv=None) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+')
    ap.add_argument('--strings', type=int, default=12, metavar='N',
                    help='show N longest printable strings (default 12; 0 hides)')
    ap.add_argument('--min-str-len', type=int, default=5)
    ap.add_argument('--no-archives', action='store_true', help='skip zip/tar listing')
    ap.add_argument('--max-size', type=float, default=200.0, metavar='MB')
    args = ap.parse_args(argv)
    for i, path in enumerate(args.files):
        if i:
            print()
        triage(path, args)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

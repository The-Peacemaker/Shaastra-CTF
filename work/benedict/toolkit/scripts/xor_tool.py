#!/usr/bin/env python3
"""XOR helpers: encrypt/decrypt with a key, single-byte brute force, repeating-key crack.

Examples:
  python scripts/xor_tool.py encrypt --key secret --text "flag{hello}" --out out.bin
  python scripts/xor_tool.py encrypt --key secret --hex 666c61677b68656c6c6f7d
  python scripts/xor_tool.py single --hex 26262235272c2f
  python scripts/xor_tool.py single --file ct.bin --top 5
  python scripts/xor_tool.py crack --file ct.bin --max-keylen 12
  python scripts/xor_tool.py crack --b64 "...." --keylen 5
"""
import argparse
import base64
import math
import re
import sys

# Approximate English character frequencies (letters + space).
FREQ = {
    ' ': 0.182, 'e': 0.102, 't': 0.075, 'a': 0.065, 'o': 0.061, 'i': 0.057,
    'n': 0.057, 's': 0.053, 'h': 0.049, 'r': 0.049, 'd': 0.034, 'l': 0.033,
    'c': 0.022, 'u': 0.022, 'm': 0.020, 'w': 0.017, 'f': 0.016, 'g': 0.016,
    'y': 0.014, 'p': 0.014, 'b': 0.011, 'v': 0.008, 'k': 0.006, 'j': 0.001,
    'x': 0.001, 'q': 0.001, 'z': 0.001, '1': 0.002, '2': 0.002, '3': 0.001,
    '4': 0.001, '5': 0.001, '6': 0.001, '7': 0.001, '8': 0.001, '9': 0.001,
    '0': 0.002, '{': 0.002, '}': 0.002, '_': 0.005, '-': 0.003, '.': 0.003,
    ',': 0.003, '!': 0.001, '?': 0.001, ':': 0.001, ';': 0.001, "'": 0.002,
    '"': 0.001, '/': 0.001, '(': 0.001, ')': 0.001, '=': 0.001, '+': 0.001,
    '\n': 0.005,
}
LOG_FREQ = {k: math.log(v) for k, v in FREQ.items()}
OOV_LOG = math.log(0.0004)


def score(data: bytes) -> float:
    """Higher is more English-like. Non-printable bytes are heavily penalised."""
    total = 0.0
    for b in data:
        if b in (9, 10, 13):
            # rare in single-line XOR'd text; must score well below a normal space
            total += LOG_FREQ['\n']
            continue
        if b < 32 or b > 126:
            total -= 12.0
            continue
        ch = chr(b).lower()
        total += LOG_FREQ.get(ch, OOV_LOG)
    return total


def xor_bytes(data: bytes, key: bytes) -> bytes:
    if not key:
        raise ValueError('empty key')
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def decode_input(args) -> bytes:
    if getattr(args, 'text', None) is not None:
        return args.text.encode('utf-8')
    if getattr(args, 'hex', None) is not None:
        h = re.sub(r'\s+', '', args.hex)
        if h[:2].lower() == '0x':
            h = h[2:]
        return bytes.fromhex(h)
    if getattr(args, 'b64', None) is not None:
        s = re.sub(r'\s+', '', args.b64).replace('-', '+').replace('_', '/')
        s += '=' * (-len(s) % 4)
        return base64.b64decode(s, validate=True)
    if getattr(args, 'file', None) is not None:
        with open(args.file, 'rb') as fh:
            return fh.read()
    if not sys.stdin.isatty():
        return sys.stdin.buffer.read()
    raise SystemExit('error: no input (use --text/--hex/--b64/--file or pipe stdin)')


def preview(data: bytes, limit: int = 120) -> str:
    out = []
    for i, b in enumerate(data[:limit]):
        if b in (9, 10, 13):
            out.append({9: '\\t', 10: '\\n', 13: '\\r'}[b])
        elif 32 <= b <= 126:
            out.append(chr(b))
        else:
            out.append('.')
    s = ''.join(out)
    if len(data) > limit:
        s += '...'
    return s


def add_input_args(p):
    g = p.add_mutually_exclusive_group()
    g.add_argument('--text', help='literal text input (utf-8)')
    g.add_argument('--hex', help='hex-encoded input')
    g.add_argument('--b64', help='base64-encoded input')
    g.add_argument('-f', '--file', help='raw binary input file (default: stdin)')


def cmd_encrypt(args) -> int:
    if args.key is not None and args.key_hex is not None:
        raise SystemExit('error: use either --key or --key-hex, not both')
    if args.key_hex is not None:
        key = bytes.fromhex(re.sub(r'\s+', '', args.key_hex))
    elif args.key is not None:
        key = args.key.encode('utf-8')
    else:
        raise SystemExit('error: --key or --key-hex is required')
    data = decode_input(args)
    out = xor_bytes(data, key)
    if args.out:
        with open(args.out, 'wb') as fh:
            fh.write(out)
        print(f'wrote {len(out)} bytes to {args.out}')
    else:
        print('hex: ' + out.hex())
        print('txt: ' + preview(out))
    return 0


def cmd_single(args) -> int:
    data = decode_input(args)
    ranked = []
    for k in range(256):
        dec = xor_bytes(data, bytes([k]))
        ranked.append((score(dec), k, dec))
    ranked.sort(key=lambda t: t[0], reverse=True)
    for s, k, dec in ranked[:args.top]:
        printable = '0x%02x %r' % (k, chr(k)) if 32 <= k <= 126 else '0x%02x' % k
        print(f'key={printable:12s} score={s:9.2f}  {preview(dec)}')
    return 0


def hamming(a: bytes, b: bytes) -> int:
    return sum((x ^ y).bit_count() for x, y in zip(a, b))


def normalized_hamming(data: bytes, keylen: int, blocks: int = 8) -> float:
    chunks = [data[i * keylen:(i + 1) * keylen] for i in range(len(data) // keylen)]
    if len(chunks) < 2:
        return float('inf')
    chunks = chunks[:blocks]
    dists = [hamming(chunks[i], chunks[i + 1]) / keylen for i in range(len(chunks) - 1)]
    return sum(dists) / len(dists)


def crack_key(data: bytes, keylen: int) -> bytes:
    key = bytearray()
    for j in range(keylen):
        block = data[j::keylen]
        best_k, best_s = 0, -1e18
        for k in range(256):
            dec = bytes(b ^ k for b in block)
            s = score(dec)
            if s > best_s:
                best_s, best_k = s, k
        key.append(best_k)
    return bytes(key)


def cmd_crack(args) -> int:
    data = decode_input(args)
    if args.keylen:
        lengths = [args.keylen]
    else:
        maxlen = min(args.max_keylen, max(1, len(data) // 2))
        scored = [(normalized_hamming(data, kl), kl) for kl in range(1, maxlen + 1)]
        scored.sort()
        lengths = [kl for _, kl in scored[:max(1, args.candidates)]]
    results = []
    for kl in lengths:
        key = crack_key(data, kl)
        dec = xor_bytes(data, key)
        results.append((score(dec), kl, key, dec))
    results.sort(key=lambda t: t[0], reverse=True)
    for s, kl, key, dec in results[:args.top]:
        try:
            kdisp = repr(key.decode('utf-8'))
        except UnicodeDecodeError:
            kdisp = key.hex()
        print(f'keylen={kl:2d} key={kdisp:24s} key_hex={key.hex()} score={s:9.2f}')
        print(f'  {preview(dec, 200)}')
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('encrypt', help='XOR data with a repeating key')
    p.add_argument('--key', help='key as text')
    p.add_argument('--key-hex', help='key as hex')
    p.add_argument('-o', '--out', help='write raw result to file (default: print hex + preview)')
    add_input_args(p)
    p.set_defaults(func=cmd_encrypt)

    p = sub.add_parser('single', help='single-byte XOR brute force')
    p.add_argument('--top', type=int, default=5)
    add_input_args(p)
    p.set_defaults(func=cmd_single)

    p = sub.add_parser('crack', help='crack repeating-key XOR')
    p.add_argument('--max-keylen', type=int, default=12)
    p.add_argument('--keylen', type=int, help='force a specific key length')
    p.add_argument('--candidates', type=int, default=4, help='key lengths to try after ranking')
    p.add_argument('--top', type=int, default=3)
    add_input_args(p)
    p.set_defaults(func=cmd_crack)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == '__main__':
    raise SystemExit(main())

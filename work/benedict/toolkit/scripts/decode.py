#!/usr/bin/env python3
"""Quick encoder/decoder for the encodings that show up in CTF challenges.

Examples:
  python scripts/decode.py --b64 "c2hhc3RyYQ=="
  python scripts/decode.py --hex "666c61677b746573747d"
  python scripts/decode.py --rot 13 "synt{grfg}"
  python scripts/decode.py --morse ".... . .-.. .-.. ---"
  python scripts/decode.py --brute "666c61677b6e65737465645f626336345f6865787d"
  echo "666c6167" | python scripts/decode.py --brute
  python scripts/decode.py --b64 --encode "flag{test}"
"""
import argparse
import base64
import binascii
import re
import sys
import urllib.parse
from collections import deque

MORSE = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..',
    '0': '-----', '1': '.----', '2': '..---', '3': '...--', '4': '....-',
    '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.',
    '.': '.-.-.-', ',': '--..--', '?': '..--..', "'": '.----.', '!': '-.-.--',
    '/': '-..-.', '(': '-.--.', ')': '-.--.-', '&': '.-...', ':': '---...',
    ';': '-.-.-.', '=': '-...-', '+': '.-.-.', '-': '-....-', '_': '..--.-',
    '"': '.-..-.', '$': '...-..-', '@': '.--.-.',
}
MORSE_REV = {v: k for k, v in MORSE.items()}


def rot(text: str, n: int) -> str:
    out = []
    for ch in text:
        if 'a' <= ch <= 'z':
            out.append(chr((ord(ch) - 97 + n) % 26 + 97))
        elif 'A' <= ch <= 'Z':
            out.append(chr((ord(ch) - 65 + n) % 26 + 65))
        else:
            out.append(ch)
    return ''.join(out)


def atbash(text: str) -> str:
    out = []
    for ch in text:
        if 'a' <= ch <= 'z':
            out.append(chr(219 - ord(ch)))
        elif 'A' <= ch <= 'Z':
            out.append(chr(155 - ord(ch)))
        else:
            out.append(ch)
    return ''.join(out)


def from_binary(text: str) -> str:
    bits = re.sub(r'[^01]', '', text)
    if len(bits) < 8:
        raise ValueError('not enough bits')
    rem = len(bits) % 8
    if rem:
        bits = bits[:-rem] or bits
    out = bytearray()
    for i in range(0, len(bits) - len(bits) % 8, 8):
        out.append(int(bits[i:i + 8], 2))
    if not out:
        raise ValueError('empty')
    return out.decode('utf-8', 'backslashreplace')


def to_binary(text: str) -> str:
    return ' '.join(f'{b:08b}' for b in text.encode('utf-8'))


def from_morse(text: str) -> str:
    if not re.fullmatch(r'[.\-/\s]+', text.strip()):
        raise ValueError('not morse')
    words = [w for w in re.split(r'\s*/\s*|\s{3,}', text.strip()) if w]
    out_words = []
    for w in words:
        letters = [MORSE_REV.get(tok, '?') for tok in w.split()]
        out_words.append(''.join(letters))
    return ' '.join(out_words)


def to_morse(text: str) -> str:
    out_words = []
    for word in text.strip().upper().split():
        letters = []
        for ch in word:
            if ch not in MORSE:
                raise ValueError(f'no morse code for {ch!r}')
            letters.append(MORSE[ch])
        out_words.append(' '.join(letters))
    return ' / '.join(out_words)


def strip_ws(s: str) -> str:
    return re.sub(r'\s+', '', s)


def b64_decode(s: str, urlsafe: bool = False) -> bytes:
    s = strip_ws(s)
    if urlsafe:
        s = s.replace('-', '+').replace('_', '/')
    s += '=' * (-len(s) % 4)
    return base64.b64decode(s, validate=True)


def b32_decode(s: str) -> bytes:
    s = strip_ws(s).upper()
    s += '=' * (-len(s) % 8)
    return base64.b32decode(s, casefold=False)


def hex_decode(s: str) -> bytes:
    s = strip_ws(s)
    if s[:2].lower() == '0x':
        s = s[2:]
    if not re.fullmatch(r'[0-9a-fA-F]+', s) or len(s) % 2:
        raise ValueError('not hex')
    return bytes.fromhex(s)


def render(b: bytes) -> str:
    return b.decode('utf-8', 'backslashreplace')


def is_printable_text(s: str) -> bool:
    if len(s) < 3:
        return False
    good = sum(1 for ch in s if ch.isprintable() or ch in '\r\n\t')
    return good / len(s) >= 0.92 and any(ch.isalnum() for ch in s)


# -- brute-force transforms (encoding chains only; explicit ROT/Atbash below) --

def _t_hex(s: str) -> str:
    return render(hex_decode(s))


def _t_b64(s: str) -> str:
    return render(b64_decode(s, urlsafe=False))


def _t_b64url(s: str) -> str:
    return render(b64_decode(s, urlsafe=True))


def _t_b32(s: str) -> str:
    return render(b32_decode(s))


def _t_url(s: str) -> str:
    if '%' not in s and '+' not in s:
        raise ValueError('no url escapes')
    res = urllib.parse.unquote_plus(s)
    if res == s:
        raise ValueError('no change')
    return res


def _t_binary(s: str) -> str:
    bits = re.sub(r'[^01]', '', s)
    if len(bits) < 8 or len(re.sub(r'[01\s]', '', s)) > 0:
        raise ValueError('not binary')
    return from_binary(s)


def _t_morse(s: str) -> str:
    return from_morse(s)


def _t_reverse(s: str) -> str:
    res = s[::-1]
    if res == s:
        raise ValueError('palindrome')
    return res


BRUTE_TRANSFORMS = [
    ('hex', _t_hex),
    ('base64', _t_b64),
    ('base64url', _t_b64url),
    ('base32', _t_b32),
    ('url', _t_url),
    ('binary', _t_binary),
    ('morse', _t_morse),
    ('reverse', _t_reverse),
]


def brute(start: str, max_depth: int = 4, max_nodes: int = 800, max_show: int = 60) -> int:
    queue = deque([(start.strip(), [])])
    seen = {start.strip()}
    nodes = 0
    found = []
    # matches of the form word{...} are likely flags
    flag_re = re.compile(r'[A-Za-z0-9_]{1,24}\{[^{}\r\n]{1,200}\}')
    while queue and nodes < max_nodes:
        cur, path = queue.popleft()
        nodes += 1
        for name, fn in BRUTE_TRANSFORMS:
            try:
                nxt = fn(cur)
            except Exception:
                continue
            if not nxt or nxt == cur or nxt in seen or len(nxt) > 2_000_000:
                continue
            seen.add(nxt)
            p = path + [name]
            if is_printable_text(nxt):
                found.append((len(p), p, nxt))
            if len(p) < max_depth:
                queue.append((nxt, p))
    found.sort(key=lambda x: (x[0], len(x[2])))
    shown = 0
    already = set()
    for depth, path, text in found:
        if text in already:
            continue
        already.add(text)
        line = f"[{' -> '.join(path)}] {text}"
        if flag_re.search(text):
            line += '   <-- flag-like'
        print(line)
        shown += 1
        if shown >= max_show:
            print(f'... ({len(found) - shown} more candidates truncated)')
            break
    if not shown:
        print('no printable candidates found', file=sys.stderr)
        return 1
    return 0


def main(argv=None) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')

    ap = argparse.ArgumentParser(
        description='Encode/decode CTF encodings (value or stdin).',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument('value', nargs='?', help='value to process (default: read stdin)')
    ap.add_argument('--encode', action='store_true', help='encode instead of decode')
    ap.add_argument('--b64', action='store_true')
    ap.add_argument('--b64url', action='store_true')
    ap.add_argument('--b32', action='store_true')
    ap.add_argument('--hex', action='store_true')
    ap.add_argument('--url', action='store_true')
    ap.add_argument('--binary', action='store_true')
    ap.add_argument('--morse', action='store_true')
    ap.add_argument('--rot', type=int, metavar='N', help='ROT-N (decode = -N unless --encode)')
    ap.add_argument('--rot13', action='store_true')
    ap.add_argument('--atbash', action='store_true')
    ap.add_argument('--reverse', action='store_true')
    ap.add_argument('--brute', action='store_true', help='try encoding chains and print printable results')
    ap.add_argument('--depth', type=int, default=4, help='max chain depth for --brute (default 4)')
    ap.add_argument('--max-show', type=int, default=60)
    args = ap.parse_args(argv)

    if args.brute:
        if args.value is not None:
            data = args.value
        else:
            data = sys.stdin.read()
        return brute(data, max_depth=args.depth, max_show=args.max_show)

    if args.value is not None:
        raw = args.value
    else:
        if sys.stdin.isatty():
            ap.print_help()
            return 2
        raw = sys.stdin.read().rstrip('\n')

    modes = [m for m in ('b64', 'b64url', 'b32', 'hex', 'url', 'binary', 'morse',
                         'rot', 'rot13', 'atbash', 'reverse')
             if getattr(args, m)]
    if len(modes) != 1:
        ap.error('choose exactly one transformation (or --brute)')
    mode = modes[0]

    if args.encode:
        data = raw.encode('utf-8')
        if mode == 'b64':
            out = base64.b64encode(data).decode()
        elif mode == 'b64url':
            out = base64.urlsafe_b64encode(data).decode()
        elif mode == 'b32':
            out = base64.b32encode(data).decode()
        elif mode == 'hex':
            out = data.hex()
        elif mode == 'url':
            out = urllib.parse.quote(raw, safe='')
        elif mode == 'binary':
            out = to_binary(raw)
        elif mode == 'morse':
            out = to_morse(raw)
        elif mode == 'reverse':
            out = raw[::-1]
        else:
            n = args.rot if args.rot is not None else 13
            out = atbash(raw) if mode == 'atbash' else rot(raw, n)
        print(out)
        return 0

    # decode
    try:
        if mode == 'b64':
            print(render(b64_decode(raw)))
        elif mode == 'b64url':
            print(render(b64_decode(raw, urlsafe=True)))
        elif mode == 'b32':
            print(render(b32_decode(raw)))
        elif mode == 'hex':
            print(render(hex_decode(raw)))
        elif mode == 'url':
            print(urllib.parse.unquote_plus(raw))
        elif mode == 'binary':
            print(from_binary(raw))
        elif mode == 'morse':
            print(from_morse(raw))
        elif mode == 'reverse':
            print(raw[::-1])
        elif mode == 'atbash':
            print(atbash(raw))
        else:
            n = args.rot if args.rot is not None else 13
            print(rot(raw, -n))
    except (ValueError, binascii.Error, UnicodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

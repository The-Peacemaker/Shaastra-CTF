#!/usr/bin/env python3
"""RSA helpers for CTF challenges.

Numbers can be given in decimal, hex (0x...), or as a path to a file containing one.
Subcommands:
  info            show n/e/d/bits from a PEM key or from n/e args
  decrypt         decrypt c with factors (p,q), d, or a private PEM key
  fermat          factor n = p*q when p and q are close
  wiener          recover small d from (n, e)
  small-e         integer e-th root attack on c (optionally trying c + k*n)
  common-modulus  recover m from two ciphertexts under the same n

Examples:
  python scripts/rsa_tool.py info --pem pub.pem
  python scripts/rsa_tool.py decrypt --n 3233 --e 17 --p 61 --q 53 --c 2790
  python scripts/rsa_tool.py fermat --n 100140049
  python scripts/rsa_tool.py wiener --n 90581 --e 17993
  python scripts/rsa_tool.py small-e --e 3 --c 274625 --n 100000000000000000039 --kmax 100
"""
import argparse
import math
import os
import re
import sys


def parse_num(s: str) -> int:
    """Accept decimal, 0x hex, bare hex, or a path to a file holding one."""
    if os.path.isfile(s):
        with open(s, 'r', encoding='utf-8', errors='ignore') as fh:
            s = fh.read().strip()
    s = re.sub(r'\s+|_', '', s)
    if not s:
        raise ValueError('empty number')
    if s.lower().startswith('0x'):
        return int(s, 16)
    try:
        return int(s, 10)
    except ValueError:
        if re.fullmatch(r'[0-9a-fA-F]+', s):
            return int(s, 16)
        raise ValueError(f'cannot parse number: {s!r}')


def num_arg(s: str) -> int:
    try:
        return parse_num(s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc))


def show_int(label: str, value: int) -> None:
    print(f'{label} (dec) = {value}')
    print(f'{label} (hex) = {hex(value)}')


def show_plaintext(m: int, out_path: str | None = None) -> None:
    nbytes = max(1, (m.bit_length() + 7) // 8)
    raw = m.to_bytes(nbytes, 'big')
    show_int('m', m)
    try:
        txt = raw.decode('utf-8')
    except UnicodeDecodeError:
        txt = None
    if txt is not None and txt.isprintable():
        print(f'm (text) = {txt}')
    else:
        # strip leading zero bytes for display only
        stripped = raw.lstrip(b'\x00')
        if stripped and all(32 <= b < 127 or b in (9, 10, 13) for b in stripped):
            print(f'm (text) = {stripped.decode("ascii", "replace")}')
    if out_path:
        with open(out_path, 'wb') as fh:
            fh.write(raw)
        print(f'wrote {nbytes} bytes to {out_path}')


def iroot_exact(x: int, n: int):
    """Return (floor(x ** (1/n)), exact_flag) using integer binary search."""
    if x < 0 or n <= 0:
        raise ValueError('invalid root arguments')
    if x in (0, 1):
        return x, True
    lo, hi = 0, 1 << ((x.bit_length() + n - 1) // n + 1)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if mid ** n <= x:
            lo = mid
        else:
            hi = mid
    return lo, lo ** n == x


def cmd_info(args) -> int:
    if args.pem:
        from Crypto.PublicKey import RSA
        with open(args.pem, 'rb') as fh:
            key = RSA.import_key(fh.read())
        print(f'key_type = {"private" if key.has_private() else "public"}')
        print(f'bits = {key.size_in_bits()}')
        show_int('n', key.n)
        show_int('e', key.e)
        if key.has_private():
            show_int('d', key.d)
            print(f'p = {key.p}')
            print(f'q = {key.q}')
            print(f'u = {key.u}')
        return 0
    if args.n is None or args.e is None:
        raise SystemExit('error: give --pem or both --n and --e')
    print(f'bits = {args.n.bit_length()}')
    show_int('n', args.n)
    show_int('e', args.e)
    if args.d is not None:
        show_int('d', args.d)
    return 0


def cmd_decrypt(args) -> int:
    c = args.c
    if args.pem:
        from Crypto.PublicKey import RSA
        with open(args.pem, 'rb') as fh:
            key = RSA.import_key(fh.read())
        if not key.has_private():
            raise SystemExit('error: PEM key has no private part')
        m = pow(c, key.d, key.n)
        show_plaintext(m, args.out)
        return 0

    if args.n is None:
        raise SystemExit('error: --n is required (unless --pem is used)')
    n = args.n
    d = args.d
    if args.p is not None or args.q is not None:
        if args.p is None or args.q is None:
            raise SystemExit('error: give both --p and --q')
        if args.p * args.q != n:
            raise SystemExit('error: p*q != n')
        phi = (args.p - 1) * (args.q - 1)
        if args.e is None:
            raise SystemExit('error: --e is required when using p/q')
        if math.gcd(args.e, phi) != 1:
            raise SystemExit('error: gcd(e, phi) != 1')
        d = pow(args.e, -1, phi)
    if d is None:
        raise SystemExit('error: give --p/--q (with --e), --d, or --pem')
    m = pow(c, d, n)
    print(f'd = {d}')
    show_plaintext(m, args.out)
    return 0


def cmd_fermat(args) -> int:
    n = args.n
    if n % 2 == 0:
        print(f'p = 2\nq = {n // 2}')
        return 0
    a = math.isqrt(n)
    if a * a < n:
        a += 1
    for _ in range(args.limit):
        b2 = a * a - n
        b = math.isqrt(b2)
        if b * b == b2:
            p, q = a - b, a + b
            if p * q == n and p != 1:
                print(f'p = {p}')
                print(f'q = {q}')
                return 0
        a += 1
    print(f'no factors found within {args.limit} iterations', file=sys.stderr)
    return 1


def _cf(n: int, d: int):
    while d:
        a = n // d
        yield a
        n, d = d, n - a * d


def _convergents(cf):
    n0, n1, d0, d1 = 0, 1, 1, 0
    for a in cf:
        n2 = a * n1 + n0
        d2 = a * d1 + d0
        yield n2, d2
        n0, n1 = n1, n2
        d0, d1 = d1, d2


def wiener_attack(n: int, e: int):
    for k, d in _convergents(_cf(e, n)):
        if k == 0 or d == 0:
            continue
        if (e * d - 1) % k != 0:
            continue
        phi = (e * d - 1) // k
        s = n - phi + 1
        disc = s * s - 4 * n
        if disc < 0:
            continue
        r = math.isqrt(disc)
        if r * r != disc or (s + r) % 2:
            continue
        p = (s + r) // 2
        q = (s - r) // 2
        if p * q == n and p > 1 and q > 1:
            return d, p, q
    return None


def cmd_wiener(args) -> int:
    res = wiener_attack(args.n, args.e)
    if not res:
        print('Wiener attack failed (d is probably too large)', file=sys.stderr)
        return 1
    d, p, q = res
    print(f'd = {d}')
    print(f'p = {p}')
    print(f'q = {q}')
    if args.c is not None:
        m = pow(args.c, d, args.n)
        show_plaintext(m)
    return 0


def cmd_small_e(args) -> int:
    e, c = args.e, args.c
    if e < 2 or e > 64:
        raise SystemExit('error: --e should be small for this attack (2..64)')
    attempts = 0
    k_range = range(0, 1) if args.n is None else range(0, args.kmax + 1)
    for k in k_range:
        val = c + k * args.n if k else c
        root, exact = iroot_exact(val, e)
        attempts += 1
        if exact and root ** e == val:
            print(f'found with k = {k}')
            show_plaintext(root)
            return 0
    print(f'no exact {e}-th root found in {attempts} attempts', file=sys.stderr)
    return 1


def _signed_pow(base: int, exp: int, mod: int) -> int:
    if exp < 0:
        base = pow(base, -1, mod)
        exp = -exp
    return pow(base, exp, mod)


def cmd_common_modulus(args) -> int:
    n1, n2 = args.n1, args.n2 if args.n2 is not None else args.n1
    if n1 != n2:
        raise SystemExit('error: --n1 and --n2 differ; this attack needs the same modulus')
    g = math.gcd(args.e1, args.e2)
    if g != 1:
        raise SystemExit(f'error: gcd(e1, e2) = {g} != 1 (only the coprime case is implemented)')
    # extended gcd: a*e1 + b*e2 = 1
    old_r, r = args.e1, args.e2
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    a, b = old_s, old_t
    m = (_signed_pow(args.c1, a, n1) * _signed_pow(args.c2, b, n1)) % n1
    print(f'a = {a}, b = {b}')
    show_plaintext(m)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('info', help='show key parameters')
    p.add_argument('--pem', help='PEM public or private key')
    p.add_argument('--n', type=num_arg)
    p.add_argument('--e', type=num_arg)
    p.add_argument('--d', type=num_arg)
    p.set_defaults(func=cmd_info)

    p = sub.add_parser('decrypt', help='decrypt RSA ciphertext c')
    p.add_argument('--pem', help='private key PEM')
    p.add_argument('--n', type=num_arg)
    p.add_argument('--e', type=num_arg)
    p.add_argument('--d', type=num_arg)
    p.add_argument('--p', type=num_arg)
    p.add_argument('--q', type=num_arg)
    p.add_argument('--c', type=num_arg, required=True)
    p.add_argument('--out', help='write plaintext bytes to file')
    p.set_defaults(func=cmd_decrypt)

    p = sub.add_parser('fermat', help='factor n with close primes')
    p.add_argument('--n', type=num_arg, required=True)
    p.add_argument('--limit', type=int, default=2_000_000)
    p.set_defaults(func=cmd_fermat)

    p = sub.add_parser('wiener', help='recover small d')
    p.add_argument('--n', type=num_arg, required=True)
    p.add_argument('--e', type=num_arg, required=True)
    p.add_argument('--c', type=num_arg, help='optional ciphertext to decrypt once d is found')
    p.set_defaults(func=cmd_wiener)

    p = sub.add_parser('small-e', help='integer e-th root of c')
    p.add_argument('--e', type=num_arg, required=True)
    p.add_argument('--c', type=num_arg, required=True)
    p.add_argument('--n', type=num_arg)
    p.add_argument('--kmax', type=int, default=10_000)
    p.set_defaults(func=cmd_small_e)

    p = sub.add_parser('common-modulus', help='same n, two coprime exponents')
    p.add_argument('--n1', type=num_arg, required=True)
    p.add_argument('--n2', type=num_arg)
    p.add_argument('--e1', type=num_arg, required=True)
    p.add_argument('--e2', type=num_arg, required=True)
    p.add_argument('--c1', type=num_arg, required=True)
    p.add_argument('--c2', type=num_arg, required=True)
    p.set_defaults(func=cmd_common_modulus)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == '__main__':
    raise SystemExit(main())

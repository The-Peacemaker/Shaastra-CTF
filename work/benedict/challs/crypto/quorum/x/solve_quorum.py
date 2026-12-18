#!/usr/bin/env python3
"""Quorum (3-of-5 Shamir) solve.

Meera (x=2) and Kabir (x=5) kept a share from every hourly re-deal.
Each hour uses fresh coefficients a, b for every key byte, but deal()
forces a, b != 0. For one hour that excludes exactly two candidate
key-byte values: the K that would need a == 0, and the K that would
need b == 0. Intersecting over 1080 hours leaves only the true byte.
"""
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from quorum import ginv, gmul, unseal

BASE = pathlib.Path(__file__).parent

def load(name):
    rows = {}
    with open(BASE / name, newline="") as f:
        for row in csv.DictReader(f):
            rows[int(row["hour"])] = (int(row["x"]), bytes.fromhex(row["share"]))
    return rows

meera = load("shares_meera.csv")   # x = 2
kabir = load("shares_kabir.csv")   # x = 5
assert set(meera) == set(kabir)
assert all(x == 2 for x, _ in meera.values())
assert all(x == 5 for x, _ in kabir.values())
hours = sorted(meera)
print(f"hours {hours[0]}..{hours[-1]} count={len(hours)} share_len={len(meera[hours[0]][1])}")

def gf_div(a, b):
    return gmul(a, ginv(b))

# In GF(2^8) / 0x11b: 2^2 = 4 and 5^2 = 17
assert gmul(2, 2) == 4 and gmul(5, 5) == 17

candidates = [set(range(256)) for _ in range(32)]  # one set per vault-key byte

for h in hours:
    y2s = meera[h][1]
    y5s = kabir[h][1]
    for j in range(32):
        y2, y5 = y2s[j], y5s[j]
        d = y2 ^ y5
        # K that would force b == 0:  a = d/(2^5), then K = y2 ^ a*2
        k_if_b0 = y2 ^ gmul(gf_div(d, 2 ^ 5), 2)
        # K that would force a == 0:  b = d/((2^2)^(5^2)), then K = y2 ^ b*(2^2)
        k_if_a0 = y2 ^ gmul(gf_div(d, 4 ^ 17), 4)
        candidates[j].discard(k_if_b0)
        candidates[j].discard(k_if_a0)
    if h in (1, 10, 100, 500, 1080):
        sizes = [len(c) for c in candidates]
        print(f"after hour {h:4d}: min={min(sizes)} max={max(sizes)} avg={sum(sizes)/len(sizes):.2f}")

print("final candidate counts:", [len(c) for c in candidates])
assert all(len(c) == 1 for c in candidates)
key = bytes(next(iter(c)) for c in candidates)
print("vault key:", key.hex())
print(unseal((BASE / "vault.enc").read_bytes(), key).decode())

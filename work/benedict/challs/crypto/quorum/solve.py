#!/usr/bin/env python3
"""Quorum solve: intersect per-hour exclusions.

For each hour and each key byte, Meera (x=2) and Kabir (x=5) shares are
    y2 = K ^ a*2 ^ b*(2^2)      in GF(2^8)
    y5 = K ^ a*5 ^ b*(5^2)
where deal() forces a,b != 0 (1 + randbelow(255)).
Given (y2,y5), exactly one K would force a=0 and exactly one (other) K
would force b=0. Those two K values are impossible for that hour.
Intersecting the 254 survivors over 1080 independent hours leaves,
in practice, only the true key byte.
"""
import csv, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "x"))
from quorum import gmul, ginv, unseal

BASE = pathlib.Path(__file__).parent / "x"

def load(name):
    rows = {}
    with open(BASE / name, newline="") as f:
        for row in csv.DictReader(f):
            rows[int(row["hour"])] = (int(row["x"]), bytes.fromhex(row["share"]))
    return rows

meera = load("shares_meera.csv")  # x=2
kabir = load("shares_kabir.csv")  # x=5
assert set(meera) == set(kabir)
assert all(x == 2 for x, _ in meera.values())
assert all(x == 5 for x, _ in kabir.values())
hours = sorted(meera)
print(f"hours: {hours[0]}..{hours[-1]}  count={len(hours)}  share_len={len(meera[hours[0]][1])}")

def div(a, b):
    return gmul(a, ginv(b))

# GF squares: 2^2 = 4, 5^2 = 17 (in GF(2^8) with poly 0x11b)
assert gmul(2, 2) == 4 and gmul(5, 5) == 17

candidates = [set(range(256)) for _ in range(32)]
for h in hours:
    y2s = meera[h][1]
    y5s = kabir[h][1]
    for j in range(32):
        y2, y5 = y2s[j], y5s[j]
        d = y2 ^ y5
        # K that would require b == 0:  a = d/(2^5), K = y2 ^ a*2
        k_if_b0 = y2 ^ gmul(div(d, 2 ^ 5), 2)
        # K that would require a == 0:  b = d/((2^2)^(5^2)), K = y2 ^ b*(2^2)
        k_if_a0 = y2 ^ gmul(div(d, 4 ^ 17), 4)
        candidates[j].discard(k_if_b0)
        candidates[j].discard(k_if_a0)
    if h in (1, 10, 100, 500, 1080):
        sizes = [len(c) for c in candidates]
        print(f"after hour {h:4d}: candidate sizes min={min(sizes)} max={max(sizes)} avg={sum(sizes)/len(sizes):.2f}")

print("final candidate counts:", [len(c) for c in candidates])
assert all(len(c) == 1 for c in candidates), "not unique!"
key = bytes(next(iter(c)) for c in candidates)
print("recovered vault key (hex):", key.hex())

blob = (BASE / "vault.enc").read_bytes()
print("vault plaintext:", unseal(blob, key).decode())

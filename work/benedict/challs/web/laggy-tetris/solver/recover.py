"""Recover xorshift128+ state from /api/start response (scores + deal) using z3."""
import json
import os
import sys
import time
from z3 import BitVec, BitVecVal, Solver, LShR, If, Or, sat

PIECES = "IJLOSTZ"


def bags_from_deal(deal):
    idx = {c: i for i, c in enumerate(PIECES)}
    assert len(deal) % 7 == 0
    return [[idx[c] for c in deal[k:k + 7]] for k in range(0, len(deal), 7)]


def _build_solver(scores, deal, with_deal):
    a0 = BitVec("a0", 64)
    b0 = BitVec("b0", 64)

    def step(a, b):
        x = a ^ (a << 23)
        nb = x ^ b ^ LShR(x, 18) ^ LShR(b, 5)
        out = nb + b
        return b, nb, out

    s = Solver()
    a, b = a0, b0
    for sc in scores:
        a, b, o = step(a, b)
        s.add(LShR(o, 12) == BitVecVal(sc, 64))

    if with_deal:
        for final in bags_from_deal(deal):
            arr = list(range(7))
            for i in range(6, 0, -1):
                n = i + 1
                a, b, o = step(a, b)
                jv = LShR(LShR(o, 11) * BitVecVal(n, 64), 53)
                sel = arr[0]
                for k in range(1, i + 1):
                    sel = If(jv == k, arr[k], sel)
                new = list(arr)
                new[i] = sel
                for p in range(i):
                    new[p] = If(jv == p, arr[i], arr[p])
                arr = new
            for p in range(7):
                s.add(arr[p] == final[p])
    return s, a0, b0


def recover(scores, deal, timeout_ms=None, deal_timeout_ms=60000):
    """Fast path: solve from 4 leaked scores alone (~1s), then verify against deal.
    Fallback: full scores+deal constraints if verification fails or multiple models."""
    t0 = time.time()
    s, a0, b0 = _build_solver(scores, deal, with_deal=False)
    if timeout_ms:
        s.set("timeout", timeout_ms)
    r = s.check()
    dt = time.time() - t0
    if r != sat:
        return None, dt, r
    m = s.model()
    aa, bb = m[a0].as_long(), m[b0].as_long()
    seed = aa.to_bytes(8, "little") + bb.to_bytes(8, "little")
    if verify_seed(seed, scores, deal):
        return seed, dt, r
    # fallback: full constraints
    t1 = time.time()
    s2, a20, b20 = _build_solver(scores, deal, with_deal=True)
    s2.set("timeout", deal_timeout_ms)
    r2 = s2.check()
    dt2 = time.time() - t1
    if r2 != sat:
        return None, dt + dt2, r2
    m2 = s2.model()
    seed = m2[a20].as_long().to_bytes(8, "little") + m2[b20].as_long().to_bytes(8, "little")
    return seed, dt + dt2, r2


def verify_seed(seed, scores, deal):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from engine import Game, Rng
    rng = Rng(seed)
    sc = [rng.next() >> 12 for _ in range(4)]
    g = Game(seed)
    return sc == scores and g.deal == deal


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "start.json"
    data = json.load(open(path))
    seed, dt, r = recover(data["scores"], data["deal"], timeout_ms=120000)
    print("result", r, "in %.2fs" % dt)
    if seed:
        print("seed", seed.hex())
        print("verify", verify_seed(seed, data["scores"], data["deal"]))

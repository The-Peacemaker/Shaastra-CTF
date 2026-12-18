#!/usr/bin/env python3
"""Torsion solver.

Verified per-iteration formula (t = 0..127, idx = t % 32, pass = t // 32):
  X   = B[idx]                    pass-input buffer byte at idx
  CUR = B[idx+1]  (idx < 31)      next pass-input byte (not yet overwritten)
        V[0]      (idx == 31)     this pass's first output (torus wrap cell)
  L   = B[31] if idx == 0 and pass > 0 else (B[0] if idx == 0 and pass == 0 else V[idx-1])
        -- in the Befunge code the stored L cell holds the previous V, and at
           idx == 0 it still holds the last V of the previous pass (= B[31]),
           except pass 0 idx 0 where it holds B[0].  For the calculation the
           term is s*L*CUR with that L.
  Bd  = (Vprev_global % 9) + 1,  Vprev_global = previous V (init: Bd=3, s=+1)
  s   = -1 if Vprev_global odd else +1
  V   = fmod( X*Bd + s*L*CUR + Anew[t] + 63001, 251 )
  Anew[t] is input-independent (measured once from any run).
  Bnext/Onext for the next iteration are written from V (digit/op cells),
  which is exactly Bd/s above.

Inversion per pass (out = V[0..31], want B):
  idx=0 equation involves B[0] twice (X and L at pass 0; X in X*Bd and CUR=B[1]
  known at pass>0... handled by brute force): brute B[0] in range, then go
  backward idx=1..31 is forward... simplest robust method: brute B[0] (251
  options), then for idx=1..31 forward-solve is impossible (X unknown appears
  with CUR=B[idx+1] unknown).  Instead go backward: idx=30..1 need CUR=B[idx+1]
  (known from the step above, starting from idx=31).
  idx=31 needs CUR=V[0] (=out[0], known!) and L=out[30] (known) -> solve B[31].
  Then idx=30..1 backward as usual.  Finally check idx=0 equation.
Required final buffer R from rows 2/3 of torsion.bf.
"""
import sys, math
sys.path.insert(0, '.')
from instrument import run_trace
import befunge

src = open('torsion.bf').read()

def extract_Anew():
    r = run_trace(src, 'Shaastra{' + 'A'*22 + '}', collect={'p'})
    ps = [e for e in r['events'] if e[0] == 'p']
    evs = [e for e in ps if e[1] > 3800]
    groups = []; cur = []
    for e in evs:
        cur.append(e)
        if e[4] == 1 and e[5] == 4:
            groups.append(cur); cur = []
    rows = []
    for gr in groups[1:]:
        d = {}
        for e in gr:
            _, step, x, y, xx, yy, v, old = e
            if (xx, yy) == (2, 4): d['Anew'] = v
        rows.append(d)
    return [d['Anew'] for d in rows]

Anew = extract_Anew()
assert len(Anew) == 128

T2 = "AJMFMOAMLMAEDGNHBACOFPPBKMJCENFJ"
T3 = "MMENLGNMMBAAHMIIIGBPBDBMNLHLKDMN"
R = [(ord(T3[i]) - 65) + 16 * (ord(T2[i]) - 65) for i in range(32)]

def fmod(a, b):
    return int(math.fmod(a, b))

def invert_pass(out, p):
    lo, hi = (0, 255) if p == 0 else (0, 250)
    sols = []
    for B0 in range(lo, hi + 1):
        B = [None] * 32
        B[0] = B0
        ok = True
        # idx = 31..1 backward; CUR_31 = out[0]
        for idx in range(31, 0, -1):
            t = p * 32 + idx
            CUR = out[0] if idx == 31 else B[idx + 1]
            Vprev = out[idx - 1]
            Bd = (Vprev % 9) + 1
            s = -1 if (Vprev % 2 != 0) else 1
            # solve B[idx]*Bd + s*Vprev*CUR + Anew[t] + 63001 == out[idx] (mod 251),
            # with inner >= 0 so fmod == % 251 (true since Bd*B>=0, Anew+63001 >= 63001 > |s*Vprev*CUR| max 62500 when B>=0... Vprev<=250,CUR<=255 => 63750 possible >63001+... check inner>=0 explicitly)
            rhs = (out[idx] - s * Vprev * CUR - Anew[t] - 63001) % 251
            cand = [x for x in range(lo, hi + 1) if (Bd * x) % 251 == rhs]
            # filter by exact fmod equality (handles any negative-inner edge case)
            cand = [x for x in cand if fmod(x * Bd + s * Vprev * CUR + Anew[t] + 63001, 251) == out[idx]]
            if len(cand) != 1:
                ok = False; break
            B[idx] = cand[0]
        if not ok:
            continue
        # idx = 0 check: L0 = B[31] always (row 9 stores buf[(idx+31)%32] into the
        # L cell; at idx=0 that is B[31], and for pass>0 it is also the previous
        # pass's last V).  Bd0/s0: pass 0 uses the initial Bd=3, s=+1.
        t0 = p * 32
        L0 = B[31]
        if p == 0:
            Bd0, s0 = 3, 1
        else:
            Bd0 = (B[31] % 9) + 1
            s0 = -1 if (B[31] % 2 != 0) else 1
        inner0 = B0 * Bd0 + s0 * L0 * B[1] + Anew[t0] + 63001
        if fmod(inner0, 251) == out[0]:
            sols.append(list(B))
    if len(sols) != 1:
        raise ValueError(f'pass {p}: {len(sols)} solutions')
    return sols[0]

B3 = invert_pass(R, 3);  print('out_2 =', B3)
B2 = invert_pass(B3, 2); print('out_1 =', B2)
B1 = invert_pass(B2, 1); print('out_0 =', B1)
B0 = invert_pass(B1, 0); print('flag bytes =', B0)
flag = bytes(B0).decode()
print('FLAG:', flag)
print('befunge run ->', repr(befunge.run(src, flag)))

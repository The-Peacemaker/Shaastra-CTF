import sys, math
sys.path.insert(0, '.')
from instrument import run_trace
import befunge
src = open('torsion.bf').read()

def extract(inp):
    r = run_trace(src, inp, collect={'p'})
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
            if (xx, yy) == (4, 4): d['L'] = v
            if (xx, yy) == (5, 4): d['CUR'] = v
            if (xx, yy) == (2, 4): d['Anew'] = v
            if (xx, yy) == (3, 4): d['V'] = v
        rows.append(d)
    return rows

rows0 = extract('Shaastra{' + 'A'*22 + '}')
Anew = [d['Anew'] for d in rows0]
assert len(Anew) == 128

T2 = "AJMFMOAMLMAEDGNHBACOFPPBKMJCENFJ"
T3 = "MMENLGNMMBAAHMIIIGBPBDBMNLHLKDMN"
R = [(ord(T3[i]) - 65) + 16 * (ord(T2[i]) - 65) for i in range(32)]

def solve_in_range(coef, rhs, mod, lo, hi):
    return [x for x in range(lo, hi + 1) if (coef * x) % mod == rhs % mod]

def invert_pass(out_buf, p):
    lo, hi = (0, 255) if p == 0 else (0, 250)
    t31, t0 = p*32 + 31, p*32
    Vprev31 = out_buf[30]
    Bd31 = (Vprev31 % 9) + 1
    s31 = -1 if (Vprev31 % 2 != 0) else 1
    sols = []
    for B0 in range(lo, hi + 1):
        # idx31: CUR31 = B0 (wrap), L31 = Vprev31, unknown B31
        rhs31 = out_buf[31] - s31*Vprev31*B0 - Anew[t31] - 63001
        for B31 in solve_in_range(Bd31, rhs31, 251, lo, hi):
            B = [None]*32
            B[0] = B0; B[31] = B31
            ok = True
            for idx in range(30, 0, -1):
                t = p*32 + idx
                CUR = B[idx+1]
                Vprev = out_buf[idx-1]
                Bd = (Vprev % 9) + 1
                s = -1 if (Vprev % 2 != 0) else 1
                rhs = out_buf[idx] - s*Vprev*CUR - Anew[t] - 63001
                cand = solve_in_range(Bd, rhs, 251, lo, hi)
                if len(cand) != 1:
                    ok = False; break
                B[idx] = cand[0]
            if not ok:
                continue
            # idx0 check
            if p == 0:
                Bd0, s0 = 3, 1
            else:
                Bd0 = (B[31] % 9) + 1
                s0 = -1 if (B[31] % 2 != 0) else 1
            inner0 = B0*Bd0 + s0*B0*B[1] + Anew[t0] + 63001
            if int(math.fmod(inner0, 251)) == out_buf[0]:
                sols.append(list(B))
    if len(sols) != 1:
        raise ValueError(f'pass{p}: {len(sols)} solutions')
    return sols[0]

B3 = invert_pass(R, 3); print('B3 (out_2):', B3)
B2 = invert_pass(B3, 2); print('B2 (out_1):', B2)
B1 = invert_pass(B2, 1); print('B1 (out_0):', B1)
B0 = invert_pass(B1, 0); print('B0 (flag bytes):', B0)
flag = bytes(B0).decode()
print('FLAG:', flag)
print('befunge run ->', repr(befunge.run(src, flag)))

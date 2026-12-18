import sys, math
sys.path.insert(0, '.')
from instrument import run_trace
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
            if (xx, yy) == (8, 10): d['Bnext'] = v
            if (xx, yy) == (4, 11): d['Onext'] = v
        rows.append(d)
    Aprev = 137; Bprev = 51; Oprev = 43
    for t, d in enumerate(rows):
        d['t'] = t; d['Aprev'] = Aprev; d['Bprev'] = Bprev; d['Oprev'] = Oprev
        Aprev = d['Anew']; Bprev = d['Bnext']; Oprev = d['Onext']
    return rows, r['grid'][1][1:33]

rows, final = extract('Shaastra{' + 'A'*22 + '}')
Anew = [d['Anew'] for d in rows]
inp = 'Shaastra{' + 'A'*22 + '}'
B0 = list(inp.encode())

def fmod(a, b): return int(math.fmod(a, b))

# For each t, with known CUR (observed), L (observed), Anew (observed), Bd=Bprev-48, s from Oprev:
# try formulas:
#  F1: V == fmod( s*(L*CUR) + Anew + 63001 + X*Bd?, 251) -- X unknown per t; solve for X implied: X = ((V - s*L*CUR - Anew - 63001) mod251) * inv(Bd) mod251 (if Bd invertible mod251; 251 prime, Bd 1..9 nonzero invertible)
# Then compare implied X to candidates: Bpass[idx], L, CUR, Aprev...
# Bpass per pass: p0 inp, p>=1 previous V list.
passes_B = [B0]
for p in range(1, 4):
    passes_B.append([rows[(p-1)*32+i]['V'] for i in range(32)])

inv = {}
for a in range(1, 10):
    inv[a] = pow(a, -1, 251)

print('t idx Bd s | impliedX | Bpass[idx] L CUR Aprev')
for t in range(0, 16):
    d = rows[t]
    p, idx = divmod(t, 32)
    Bd = d['Bprev'] - 48
    s = 1 if d['Oprev'] == 43 else -1
    rhs = (d['V'] - s*d['L']*d['CUR'] - d['Anew'] - 63001) % 251
    Ximp = (rhs * inv[Bd]) % 251
    print(f"{t:3d} {idx:2d} Bd={Bd} s={s:+d} Ximp={Ximp:3d} Bpass={passes_B[p][idx]:3d} L={d['L']:3d} CUR={d['CUR']:3d} Aprev={d['Aprev']:3d} Anew={d['Anew']:3d} V={d['V']:3d}")
print('--- t=96..111 (pass3) ---')
for t in range(96, 112):
    d = rows[t]
    p, idx = divmod(t, 32)
    Bd = d['Bprev'] - 48
    s = 1 if d['Oprev'] == 43 else -1
    rhs = (d['V'] - s*d['L']*d['CUR'] - d['Anew'] - 63001) % 251
    Ximp = (rhs * inv[Bd]) % 251
    print(f"{t:3d} {idx:2d} Bd={Bd} s={s:+d} Ximp={Ximp:3d} Bpass={passes_B[p][idx]:3d} L={d['L']:3d} CUR={d['CUR']:3d} Aprev={d['Aprev']:3d} Anew={d['Anew']:3d} V={d['V']:3d}")

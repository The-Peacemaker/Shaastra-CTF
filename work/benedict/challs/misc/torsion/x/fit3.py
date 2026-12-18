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
        if e[4] == 1 and e[5] == 4: groups.append(cur); cur = []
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

def fmod(a, b): return int(math.fmod(a, b))

for inp in ['Shaastra{' + 'A'*22 + '}', 'A'*32, 'B'*32]:
    rows, final = extract(inp)
    Anew = [d['Anew'] for d in rows]
    print('===', inp[:12])
    # For each t, solve for Ximp assuming V = fmod(X*Bd + s*L*CUR + Anew + 63001, 251), using OBSERVED L,CUR,Bd,s.
    # Ximp is then whatever X must be. Compare Ximp to Bpass[idx] and to L.
    inv = {a: pow(a, -1, 251) for a in range(1, 10)}
    Bpass = [list(inp.encode()[:32])]
    for p in range(1, 4):
        Bpass.append([rows[(p-1)*32+i]['V'] for i in range(32)])
    badX = badL = 0
    for t, d in enumerate(rows):
        p, idx = divmod(t, 32)
        Bd = d['Bprev'] - 48
        s = 1 if d['Oprev'] == 43 else -1
        rhs = (d['V'] - s*d['L']*d['CUR'] - d['Anew'] - 63001) % 251
        Ximp = (rhs * inv[Bd]) % 251
        if Ximp != Bpass[p][idx] % 251: badX += 1
        if Ximp != d['L'] % 251: badL += 1
        if t in (0, 31, 32, 63, 64, 95, 96, 127):
            print(f" t={t} idx={idx} Ximp={Ximp} Bpass={Bpass[p][idx]} L={d['L']} CUR={d['CUR']} Bd={Bd} s={s}")
    print(f' badX={badX}/128 (Ximp vs Bpass), badL={badL}/128 (Ximp vs L)')
    # Check idx31 Ximp vs Bpass[31] and CUR31 identity: CUR31 should equal Bpass_next[0]? or Bpass[0]?
    for t in [31, 63, 95, 127]:
        p, idx = divmod(t, 32)
        print(f"  CUR t={t}: {rows[t]['CUR']}  Bpass[p][0]={Bpass[p][0]}  Bpass[p][31]={Bpass[p][31]}")

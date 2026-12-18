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

inp = 'Shaastra{' + 'A'*22 + '}'
rows, final = extract(inp)
Anew = [d['Anew'] for d in rows]
Bpass = [list(inp.encode()[:32])]
for p in range(1, 4):
    Bpass.append([rows[(p-1)*32+i]['V'] for i in range(32)])

# For each t: CUR observed. Candidates: Bpass[p][(idx+1)%32], Bpass[p][idx], next pass B? , Vprev, etc.
# Also Ximp==Bpass[p][idx] confirmed. Now: what is CUR in terms of Bpass?
print('t idx CUR | B[idx] B[idx+1] B[0] B[31] | matches')
for t in list(range(0, 5)) + [30, 31, 32, 33, 62, 63, 64, 95, 96, 127]:
    d = rows[t]; p, idx = divmod(t, 32); B = Bpass[p]
    cands = {'B[idx]': B[idx], 'B[idx+1]': B[(idx+1) % 32], 'B[0]': B[0], 'B[31]': B[31]}
    hits = [k for k, v in cands.items() if v == d['CUR']]
    print(f"t={t:3d} idx={idx:2d} CUR={d['CUR']:3d} {cands} hits={hits} L={d['L']}")
# Global: count hits per candidate definition
from collections import Counter
cnt = Counter()
for t, d in enumerate(rows):
    p, idx = divmod(t, 32); B = Bpass[p]
    for name, val in [('B[idx]', B[idx]), ('B[idx+1]', B[(idx+1)%32]), ('B[0]', B[0]), ('B[31]', B[31])]:
        if val == d['CUR']: cnt[name] += 1
print('CUR match counts /128:', dict(cnt))
# Maybe CUR = buffer cell (1,idx+1) at time of read = for idx<31: B[idx+1] (not yet overwritten), for idx=31: cell x=32 = B[31] just overwritten?? No: read happens before write at same idx... At idx31, buffer[31] still = B[31] (pass input), buffer[32] = 33rd char/-1/Vprev31?
# Observed CUR31 pass0 = 19 = V0 pass0. Pass1 CUR31=169=V31 pass0? rows[31].V=81, rows[0].V=19. CUR63=169=rows[32].V. CUR95=83=rows[64].V. CUR127=15=rows[96].V.
# So CUR31_p = V0 of pass p! And CUR_idx for idx<31 = B[idx+1] (check counts).
print('CUR31 vs V0 same pass:', [(rows[p*32+31]['CUR'], rows[p*32]['V']) for p in range(4)])
print('CUR0 vs B[1]:', [(rows[p*32]['CUR'], Bpass[p][1]) for p in range(4)])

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
    return rows

rows = extract('Shaastra{' + 'A'*22 + '}')
Anew = [d['Anew'] for d in rows]

def fmod(a, b): return int(math.fmod(a, b))

def forward_pass(Bin, p, prevV):
    out = []
    for idx in range(32):
        t = p*32 + idx
        CUR = Bin[(idx+1) % 32]
        X = Bin[idx]
        if idx == 0:
            if p == 0: Bd, s = 3, 1
            else:
                Bd = (prevV % 9) + 1
                s = -1 if (prevV % 2 != 0) else 1
            Lterm = X
        else:
            Vprev = out[idx-1]
            Bd = (Vprev % 9) + 1
            s = -1 if (Vprev % 2 != 0) else 1
            Lterm = Vprev
        inner = X*Bd + s*Lterm*CUR + Anew[t] + 63001
        out.append(fmod(inner, 251))
    return out

inp = 'Shaastra{' + 'A'*22 + '}'
B = list(inp.encode()); prevV = None
ok_all = True
for p in range(4):
    V = forward_pass(B, p, prevV)
    traceV = [rows[p*32+i]['V'] for i in range(32)]
    print(f'pass{p} forward match: {V==traceV}')
    if V != traceV:
        ok_all = False
        for i,(a,b) in enumerate(zip(V,traceV)):
            if a!=b: print(f'  idx{i} fwd={a} trace={b}')
    prevV = V[31]; B = V
print('forward all ok:', ok_all)

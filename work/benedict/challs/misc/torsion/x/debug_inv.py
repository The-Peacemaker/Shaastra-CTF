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

def forward_pass(Bin, p, prevV):
    """Simulate one pass with formula; prevV = last V of previous pass (or None for p0 with init Bd=3,Op=+).
    Returns V list."""
    out = []
    for idx in range(32):
        t = p*32 + idx
        CUR = Bin[(idx+1) % 32]
        X = Bin[idx]
        if idx == 0:
            if p == 0:
                Bd, s = 3, 1
            else:
                Bd = (prevV % 9) + 1
                s = -1 if (prevV % 2 != 0) else 1
            Lterm = X  # L=X at idx0
        else:
            Vprev = out[idx-1]
            Bd = (Vprev % 9) + 1
            s = -1 if (Vprev % 2 != 0) else 1
            Lterm = Vprev
        inner = X*Bd + s*Lterm*CUR + Anew[t] + 63001
        out.append(int(math.fmod(inner, 251)))
    return out

# test forward on known input
inp = 'Shaastra{' + 'A'*22 + '}'
B = list(inp.encode())
prevV = None
for p in range(4):
    V = forward_pass(B, p, prevV)
    print(f'pass{p} V[:6]={V[:6]} traceV[:6]={[rows[p*32+i]["V"] for i in range(6)]} match={V==[rows[p*32+i]["V"] for i in range(32)]}')
    prevV = V[31]
    B = V
print('forward final[:6]', B[:6], 'actual final[:6]', final[:6])

# Now test invert_pass logic on pass3 of this known run
out_buf = [rows[96+i]['V'] for i in range(32)]
true_B = [rows[64+i]['V'] for i in range(32)]  # pass3 input = pass2 output
print('true_B3[:8]', true_B[:8], 'out3[:8]', out_buf[:8])
# check CUR wrap: rows CUR at t=127 should be true_B[0]
print('CUR127', rows[127]['CUR'], 'true_B[0]', true_B[0])
print('CUR96', rows[96]['CUR'], 'true_B[1]', true_B[1])
# Bd0 from prevV = rows[95].V
print('prevV pass3 (t95 V)', rows[95]['V'], 'Bd0=', (rows[95]['V']%9)+1, 'Bprev cell at t96:', rows[96]['Bprev'])
# check idx0 inner with true values
Bd0 = (rows[95]['V'] % 9) + 1
s0 = -1 if (rows[95]['V'] % 2 != 0) else 1
inner0 = true_B[0]*Bd0 + s0*true_B[0]*true_B[1] + Anew[96] + 63001
print('idx0 inner', inner0, 'fmod', int(math.fmod(inner0,251)), 'V96', rows[96]['V'])
# check idx1..30 backward solving with true B
for idx in [1,2,30]:
    t = 96+idx
    CUR = true_B[(idx+1)%32]
    Vprev = out_buf[idx-1]
    Bd = (Vprev%9)+1
    s = -1 if (Vprev%2!=0) else 1
    rhs = out_buf[idx] - s*Vprev*CUR - Anew[t] - 63001
    print(f'idx{idx} Bd={Bd} rhs={rhs} rhs%251={rhs%251} trueB={true_B[idx]} check={(Bd*true_B[idx])%251==rhs%251}')

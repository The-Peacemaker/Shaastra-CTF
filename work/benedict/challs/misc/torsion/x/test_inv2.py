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
        rows.append(d)
    return rows, r['grid'][1][1:33]

rows, final = extract('Shaastra{' + 'A'*22 + '}')
Anew = [d['Anew'] for d in rows]

def fmod(a, b): return int(math.fmod(a, b))

def forward_pass(Bin, p):
    out = []
    for idx in range(32):
        t = p*32 + idx
        CUR = Bin[(idx+1) % 32]
        X = Bin[idx]
        if idx == 0:
            if p == 0: Bd, s = 3, 1
            else:
                prevV = Bin[31]  # previous pass last V = current pass input B[31]
                Bd = (prevV % 9) + 1
                s = -1 if (prevV % 2 != 0) else 1
            Lterm = Bin[31]
        else:
            Vprev = out[idx-1]
            Bd = (Vprev % 9) + 1
            s = -1 if (Vprev % 2 != 0) else 1
            Lterm = Vprev
        inner = X*Bd + s*Lterm*CUR + Anew[t] + 63001
        out.append(fmod(inner, 251))
    return out

inp = 'Shaastra{' + 'A'*22 + '}'
B = list(inp.encode())
ok = True
for p in range(4):
    V = forward_pass(B, p)
    traceV = [rows[p*32+i]['V'] for i in range(32)]
    print(f'pass{p} match={V==traceV}')
    if V != traceV:
        ok = False
        for i,(a,b) in enumerate(zip(V,traceV)):
            if a!=b: print(f'  idx{i} fwd={a} trace={b}')
    B = V
print('all ok:', ok, 'final match:', B==final)

# Now invert pass3 of known run using solve_final logic
def solve_in_range(coef, rhs, mod, lo, hi):
    return [x for x in range(lo, hi+1) if (coef*x) % mod == rhs % mod]

def invert_pass(out_buf, p):
    lo, hi = (0,255) if p==0 else (0,250)
    sols=[]
    for B0 in range(lo,hi+1):
        B=[None]*32; B[0]=B0; good=True
        for idx in range(31,0,-1):
            t=p*32+idx; CUR=B[(idx+1)%32]
            if CUR is None: good=False; break
            Vprev=out_buf[idx-1]; Bd=(Vprev%9)+1; s=-1 if (Vprev%2!=0) else 1
            rhs=out_buf[idx]-s*Vprev*CUR-Anew[t]-63001
            cand=solve_in_range(Bd,rhs,251,lo,hi)
            if len(cand)!=1: good=False; break
            B[idx]=cand[0]
        if not good: continue
        t0=p*32
        if p==0: Bd0,s0=3,1
        else:
            Bd0=(B[31]%9)+1; s0=-1 if (B[31]%2!=0) else 1
        inner0=B0*Bd0+s0*B[31]*B[1]+Anew[t0]+63001
        if fmod(inner0,251)==out_buf[0]:
            sols.append(list(B))
    return sols

for p in [0,1,2,3]:
    out_buf=[rows[p*32+i]['V'] for i in range(32)]
    trueB = list(inp.encode()) if p==0 else [rows[(p-1)*32+i]['V'] for i in range(32)]
    sols=invert_pass(out_buf,p)
    print(f'invert pass{p}: nsols={len(sols)} match={len(sols)==1 and sols[0]==trueB}')

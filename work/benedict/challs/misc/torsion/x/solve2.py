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
            if (xx, yy) == (8, 10): d['Bnext'] = v
            if (xx, yy) == (4, 11): d['Onext'] = v
        rows.append(d)
    return rows, r['grid'][1][1:33]

rows0, _ = extract('Shaastra{' + 'A'*22 + '}')
Anew = [d['Anew'] for d in rows0]
assert len(Anew) == 128

T2 = "AJMFMOAMLMAEDGNHBACOFPPBKMJCENFJ"
T3 = "MMENLGNMMBAAHMIIIGBPBDBMNLHLKDMN"
R = [(ord(T3[i]) - 65) + 16 * (ord(T2[i]) - 65) for i in range(32)]

def solve_in_range(coef, rhs, mod, lo, hi):
    sols = []
    a = coef % mod; b = rhs % mod
    for x in range(lo, hi + 1):
        if (a * x) % mod == b:
            sols.append(x)
    return sols

def invert_pass(out_buf, p):
    """Invert pass p. out_buf = 32 V values (0..250). Returns pass-input B (32 ints).
    CUR_idx = B[idx+1] for idx<31; CUR_31 = B[0]. (torus wrap in the g reads)
    For idx>=1: Bd,s,L from out_buf[idx-1] (Vprev within pass).
    For idx=0: Bd,s from previous pass last V (or init Bd=3,+ for p=0); CUR_0 = B[1] (known by then when going backward); equation: V0 = fmod(B0*Bd + s*B0*B1 + Anew_t0 + 63001, 251) -- note L_0 = B0 (since L formula uses X=B0 in *CUR term as L*CUR with L=X for idx0? For idx>=1, term is s*L*CUR with L=Vprev. For idx0, the first '*' term is X*Bd and second term s*L*CUR where L is... at idx0 L (cell (4,4)) = B0 itself (stored at row9). So second term = s*B0*CUR0 = s*B0*B1. Yes.
    Process idx=31..1 first (each needs B[idx+1 mod 32]: for idx=31 needs B[0] -- UNKNOWN yet! So do idx=31..2..1? idx31 needs CUR=B0 (unknown). Hmm circular at the wrap point only.
    Alternative: process idx=1..31 forward? idx>=1 equations: V_idx known, CUR_idx = B[idx+1] unknown for idx<31, B[idx] unknown: one equation two unknowns -- no.
    Backward from idx=30 down to 1: CUR known (B[idx+1] just solved), L known (out[idx-1]) => B[idx] solved. Then B[1] known. Remaining unknowns B[0], and equations idx=31 (CUR=B0) and idx=0 (CUR=B1 known): two equations, one unknown B0 => brute B0 in range, check both.
    """
    B = [None]*32
    lo, hi = (0, 255) if p == 0 else (0, 250)
    # backward idx=30..1
    for idx in range(30, 0, -1):
        t = p*32 + idx
        CUR = B[idx+1]
        Vprev = out_buf[idx-1]
        Bd = (Vprev % 9) + 1
        s = -1 if (Vprev % 2 != 0) else 1
        # V = fmod(B*Bd + s*Vprev*CUR + Anew[t] + 63001, 251); require inner>=0 automatically if B>=0? s*Vprev*CUR >= -62500, +63001+Anew+Bd*B >= 501+Bd*B >0. fmod = %251.
        rhs = out_buf[idx] - s*Vprev*CUR - Anew[t] - 63001
        cand = solve_in_range(Bd, rhs, 251, lo, hi)
        if len(cand) != 1:
            raise ValueError(f'pass{p} idx{idx} Bd={Bd} rhs%251={rhs%251} cand={cand}')
        B[idx] = cand[0]
    # brute B0 satisfying idx31 and idx0 equations
    t31 = p*32 + 31
    Vprev31 = out_buf[30]
    Bd31 = (Vprev31 % 9) + 1
    s31 = -1 if (Vprev31 % 2 != 0) else 1
    t0 = p*32
    if p == 0:
        Bd0, s0 = 3, 1
    else:
        # previous pass last V is... out of previous pass, which is exactly pass-input of THIS pass = B! Vprev global = B[31]. Bd0=(B31%9)+1, s0 from B31 parity.
        Bd0 = (B[31] % 9) + 1 if False else None  # B31 unknown until B0... circular again for p>0 idx0! Previous global V = last V of prev pass = out_{p-1}[31] = B[31] (current pass input). B[31] unknown yet (depends on B0 via idx31). So brute B0 AND B31 jointly? idx31 eq relates B31,B0; idx0 eq relates B0,B31 (via Bd0,s0 from B31) and B1 known. Brute B0 in range (251 values), solve idx31 for B31 (Bd31 known from out30), then check idx0 with Bd0(B31),s0(B31). Fine.
        Bd0 = None
    sols0 = []
    for B0 in range(lo, hi+1):
        # idx31: V31 = fmod(B31*Bd31 + s31*Vprev31*B0 + Anew[t31] + 63001, 251)
        rhs31 = out_buf[31] - s31*Vprev31*B0 - Anew[t31] - 63001
        cand31 = solve_in_range(Bd31, rhs31, 251, lo, hi)
        for B31 in cand31:
            if p == 0:
                Bd0c, s0c = 3, 1
            else:
                Bd0c = (B31 % 9) + 1
                s0c = -1 if (B31 % 2 != 0) else 1
            # idx0: V0 = fmod(B0*Bd0c + s0c*B0*B[1] + Anew[t0] + 63001, 251); inner may be negative if s0c=-1 and B1 large: fmod handles sign; replicate fmod.
            inner0 = B0*Bd0c + s0c*B0*B[1] + Anew[t0] + 63001
            pred0 = int(math.fmod(inner0, 251))
            if pred0 == out_buf[0]:
                sols0.append((B0, B31))
    if len(sols0) != 1:
        raise ValueError(f'pass{p} B0/B31 sols={sols0}')
    B[0], B[31] = sols0[0]
    return B

# Invert passes 3,2,1,0. out_3 = R.
B3 = invert_pass(R, 3)
print('pass3 input (out_2):', B3)
B2 = invert_pass(B3, 2)
print('pass2 input (out_1):', B2)
B1 = invert_pass(B2, 1)
print('pass1 input (out_0):', B1)
B0 = invert_pass(B1, 0)
print('pass0 input (flag bytes):', B0)
flag = bytes(B0).decode()
print('FLAG CANDIDATE:', flag)
print('run check ->', repr(befunge.run(src, flag)))

import sys, math, random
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

def fmod(a, b):
    return int(math.fmod(a, b)) if b else 0

def predict_L(rows):
    # Given CUR sequence (original buffer, in visit order passes) + initial A=137,Bd=3,Op=+
    # simulate P2 chain; CUR here must be buffer value at visit time.
    # But CUR = next buffer element which hasn't been transformed yet in THIS pass? Order: idx visits 0..31,
    # CUR for idx is buf[idx+1] which in this pass is still old (not yet overwritten, since overwrite is at idx).
    # For idx=31, CUR = buf[32] = 33rd input char or -1.
    pass

rng = random.Random(7)
inputs = ['Shaastra{' + 'A'*22 + '}', 'A'*32, 'B'*32]
for _ in range(20):
    inputs.append(''.join(chr(rng.randint(32, 200)) for _ in range(32)))

bad = 0; total = 0
for inp in inputs:
    rows, final = extract(inp)
    # check formulas per iteration using row's own CUR (observed)
    for d in rows:
        total += 1
        bd = d['Bprev'] - 48
        # Anew formula: fmod(Vprev_digest?) -- Aprev is previous Anew; need Aprevprev.
        # We can get Aprevprev from rows[t-1] Aprev (137 for t=1)
        pass
    # Anew check with Aprevprev
    Avals = [137] + [r['Anew'] for r in rows]  # Avals[t] = Aprev at t? Avals[0]=137=Aprev_0, Avals[1]=Anew0=Aprev_1...
    for t, d in enumerate(rows):
        # Anew_t should = fmod_stuff of V_{t-1}: Aprevprev = Avals[t-1] if t>=1 else ??? for t=0: Anew0=73 fixed? Check formula with Vprev undefined -> Anew0 from 137,3?
        # digitA_t = fmod(Aprevprev,3)+6 ; for t=0 Aprevprev = ? maybe initial (4,3)? = space 32? fmod(32,3)+6=8 ... 73 = ?
        # Instead verify t>=1:
        if t >= 1:
            digitA_expected = (Avals[t-1] % 3) + 6 if Avals[t-1] >= 0 else None
            # row10 backwards: '3g' reads Aprevprev? At t=1 trace: g(4,3) gave 137 then %3=2... wait Aprevprev for t=1 is 137 (Aprev_0). digit = 2+6=8. Then / : (digit/2)+6 = 4+6=10? But trace used 9 (76). Hmm: '+' with (4,3)=137: 137%3=2, : /2 +6 => '+' pushes 6 => 2/2+6=7, +137? No trace: 137%3=2, dup, /2=1, +6=7,3,9*27... '+' at (27,10): 7+118=125? Wait stack: [959,58,9] then '+' => 67? Trace shows [959,118] at 3993: 58+60? Let's recompute: (28,10) g -> 118 (that was g at (??) reading (6,4)=0+... ). I'm mixing.
            pass

# Simpler: verify V formula given (L, CUR, Aprev, bd, Op, digitA) where digitA derived as (Aprev//3)+6? t=1: Aprev=73 -> 73//3=24... no.
# From t=1 trace: digit used in '9+3*' chain: stack before (27,10)'+' was [959,58,9] -> after '+' [959,118]?? 58+9=67 not 118. Wait trace line 3993: (27,10) '+' st=[959,118] -- that means operator at (27,10) is '+' but stack shown is BEFORE execution? In trace_torsion, trace appends BEFORE executing char with current stack. So at 3992 g, stack [959,58,9] is before g? No: print shows st at step = stack before executing that cell. At 3992 (28,10)'g' st=[959,58,9]: g pops 9,3? Hmm g pops yy,xx: 9 is yy? Actually stack [...,58,9]?? Let's not re-derive digitA from this confusing trace; instead FIT digitA per t from many runs: digitA_t is t-only (since Aseq t-only). Extract digitA_t by solving V equation for digitA given CUR,L,Aprev,bd,Op.
# V = ( Op? (L*CUR + Aprev + digitA) - 63001 ) mod 251 ... with Op from prev iter.
# So digitA = s*(V + 63001) - L*CUR - Aprev  (mod 251), where s=+1 if Op='+', -1 if Op='-'? Careful: if Op='-', V = ((L*CUR+Aprev+digitA)-63001) mod251 same! Opneg is inside: (L*CUR) OPneg (Aprev+digitA). So equation: if Op='+': inner = L*CUR + Aprev + digitA; if '-': inner = L*CUR - (Aprev+digitA). V = (inner - 63001) mod 251 (python % since fmod of positive? inner-63001 may be ... fmod negative -> negative remainder in Befunge %? interpreter uses math.fmod -> sign of dividend. But observed V always 0..250, so inner-63001 >=0? L*CUR up to ~250*250=62500 <63001... hmm inner-63001 often negative, fmod gives negative, then V stored negative? But V observed >=0 always in collect (Vrange 0..250). So maybe order is (63001 - inner)?? Let's just FIT: compute inner_candidates and see.
print('total rows checked (placeholder)')
for inp in inputs[:2]:
    rows, final = extract(inp)
    print('===', inp[:12], 'final[:6]', final[:6])
    for d in rows[:10]:
        bd = d['Bprev']-48
        s = 1 if d['Oprev']==43 else -1
        # hypothesis A: V = fmod( (s*(d['L']*d['CUR']+d['Aprev']) + 63001) , 251) ??? test both signs for digitA unknown: solve for K = V - s*(L*CUR+Aprev) mod251, see if K depends only on (t,bd)
        K = (d['V'] - s*(d['L']*d['CUR'] + d['Aprev'])) % 251
        print(f"t={d['t']} bd={bd} s={s} L={d['L']} CUR={d['CUR']} Aprev={d['Aprev']} V={d['V']} K={K}")

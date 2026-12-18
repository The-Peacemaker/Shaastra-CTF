import sys, random, json, pathlib, math
sys.path.insert(0, '.')
from instrument import run_trace
src = open('torsion.bf').read()

def extract_iters(inp):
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
    return rows

def fmod(a,b): return int(math.fmod(a,b))

rng = random.Random(999)
inputs = ['Shaastra{' + 'A'*22 + '}', 'A'*32]
for _ in range(80):
    inputs.append(''.join(chr(rng.randint(32,126)) for _ in range(32)))

# 1) A-independence check: Aprev/Anew vs L? L at t should equal previous V.
# 2) digit-from-B: try key (t?) first digit D1 = (V % Bdigit) ??? mod order: Befunge % pops b=top,a=next => a%b.
#    In row10 backwards sequence after '3g42%': stack ... Vpre, Bdigit? Let's brute hypotheses for D1/Onext2:
#    Candidate digit values available: Bprev digit bd, and computed 'digit' = ? Traces showed Dnext digit one of 1..9.
#    For THIS iter's V, the digit used must be a function of (bd, t?, A?) -- test: D1 = fmod(Vpre, bd) etc requires Vpre.
# Here Vpre unknown; instead record V (final, after all ops) -- but ops order matters.
# Print first few rows fully for hypothesis fitting.
for inp in inputs[:3]:
    rows = extract_iters(inp)
    print('===', inp[:16])
    for d in rows[:6]:
        print(d)
print('--- checks ---')
# Check L chain: L_t == V_{t-1}?
for inp in inputs[:3]:
    rows = extract_iters(inp)
    ok = all(rows[t]['L'] == rows[t-1]['V'] for t in range(1,128))
    print(inp[:10], 'L chain ok:', ok)
    # Anew as function of t only?
    print(' Anew[:6]', [r['Anew'] for r in rows[:6]])

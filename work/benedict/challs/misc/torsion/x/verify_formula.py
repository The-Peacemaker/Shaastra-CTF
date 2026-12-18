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

def fmod(a, b): return int(math.fmod(a, b))

rng = random.Random(42)
inputs = ['Shaastra{' + 'A'*22 + '}', 'A'*32, 'B'*32]
for _ in range(12):
    inputs.append(''.join(chr(rng.randint(32, 126)) for _ in range(32)))

bad = 0; total = 0
Anew_seq = None
cur31_vals = set()
for inp in inputs:
    rows, final = extract(inp)
    seq = [d['Anew'] for d in rows]
    if Anew_seq is None: Anew_seq = seq
    elif seq != Anew_seq: print('Anew seq differs!', inp[:12]); bad += 1
    for t, d in enumerate(rows):
        total += 1
        idx = t % 32
        if idx == 31: cur31_vals.add(d['CUR'])
        # X_t: pass-input buf[idx]
        if idx > 0:
            X = rows[t-1]['CUR']
        else:
            X = inp.encode()[0] if t == 0 else rows[t-1]['V']
        Bd = d['Bprev'] - 48
        s = 1 if d['Oprev'] == 43 else -1
        inner = X * Bd + s * (d['L'] * d['CUR'])
        pred = fmod(inner + d['Anew'] + 63001, 251)
        if pred != d['V']:
            bad += 1
            if bad < 8: print('MISMATCH', inp[:10], d, 'X=', X, 'pred=', pred)
    # final buffer should equal V of last pass per idx
    lastV = [rows[96+i]['V'] for i in range(32)]
    if lastV != final:
        print('final mismatch', inp[:10]); bad += 1

print(f'total={total} bad={bad} CUR31 values={sorted(cur31_vals)}')
print('Anew_seq len', len(Anew_seq))
print(Anew_seq)
# required buffer
T2 = "AJMFMOAMLMAEDGNHBACOFPPBKMJCENFJ"
T3 = "MMENLGNMMBAAHMIIIGBPBDBMNLHLKDMN"
R = [(ord(T3[i]) - 65) + 16 * (ord(T2[i]) - 65) for i in range(32)]
print('R =', R)
print('R max', max(R), 'min', min(R))

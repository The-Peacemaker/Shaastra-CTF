import sys, random, json, pathlib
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
    assert len(rows) == 128, len(rows)
    # chain Bprev/Oprev/Aprev
    Aprev = 137; Bprev = 51; Oprev = 43
    for t, d in enumerate(rows):
        d['t'] = t; d['Aprev'] = Aprev; d['Bprev'] = Bprev; d['Oprev'] = Oprev
        Aprev = d['Anew']; Bprev = d['Bnext']; Oprev = d['Onext']
    return rows, r

rng = random.Random(12345)
inputs = []
# structured + random printable
inputs.append('Shaastra{' + 'A'*22 + '}')
inputs.append('A'*32)
for _ in range(59):
    inputs.append(''.join(chr(rng.randint(32, 126)) for _ in range(32)))

Aseq = {}   # t -> (Aprev, Anew)
C1 = {}     # (t, bdigit) -> mod value
conflicts = 0
badB = badO = 0
vmin, vmax = 10**9, -10**9
samples = 0
for inp in inputs:
    rows, _r = extract_iters(inp)
    for d in rows:
        samples += 1
        t = d['t']; bdigit = d['Bprev'] - 48
        key = (t, Aseq.setdefault(t, (d['Aprev'], d['Anew'])))
        if Aseq[t] != (d['Aprev'], d['Anew']):
            conflicts += 1; print('A conflict', t, Aseq[t], d)
        # Bnext / Onext checks
        if d['Bnext'] != (d['V'] % 9) + 49:  # python % for negative differs; V>=0 expected
            badB += 1
            if badB < 5: print('B mismatch', d)
        expO = 45 if (d['V'] % 2 != 0) else 43
        if d['Onext'] != expO:
            badO += 1
            if badO < 5: print('O mismatch', d)
        vmin = min(vmin, d['V']); vmax = max(vmax, d['V'])
        s = 1 if d['Oprev'] == 43 else -1
        c1mod = (d['V'] - s * d['L'] * d['CUR'] - d['Anew'] - 63001) % 251
        k2 = (t, bdigit)
        if k2 in C1 and C1[k2] != c1mod:
            conflicts += 1
            if conflicts < 10: print('C1 conflict', k2, C1[k2], c1mod, d)
        C1[k2] = c1mod

print(f'samples={samples} runs={len(inputs)} conflicts={conflicts} badB={badB} badO={badO} Vrange=[{vmin},{vmax}]')
print('Aseq coverage t:', len(Aseq))
missing = [(t, b) for t in range(128) for b in range(1, 10) if (t, b) not in C1]
print('C1 combos covered:', len(C1), '/1152  missing:', len(missing))
print('missing first30:', missing[:30])
out = {
    'Aprev': [Aseq[t][0] for t in range(128)],
    'Anew': [Aseq[t][1] for t in range(128)],
    'C1': {f'{t},{b}': C1[(t, b)] for (t, b) in C1},
}
pathlib.Path('tables.json').write_text(json.dumps(out))
print('wrote tables.json')
# show Aseq head
print('Aprev[:8]', out['Aprev'][:8], 'Anew[:8]', out['Anew'][:8])

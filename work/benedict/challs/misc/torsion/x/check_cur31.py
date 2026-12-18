import sys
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
    return rows, r['grid'][1][1:33]

for inp in ['Shaastra{' + 'A'*22 + '}', 'A'*32, 'B'*32, 'A'*31, 'A'*40]:
    rows, final = extract(inp)
    print('=== len', len(inp), inp[:12])
    for p in range(4):
        d31 = rows[p*32+31]
        # pass-input B[31]: p==0 -> inp[31] if len>31 else -1 ; p>0 -> V of prev pass idx31
        B31 = (ord(inp[31]) if len(inp) > 31 else -1) if p == 0 else rows[(p-1)*32+31]['V']
        print(f" pass{p} CUR31={d31['CUR']} B31={B31} V31={d31['V']} matchCUR==B31:{d31['CUR']==B31}")
    print(' final[31]=', final[31], 'rows127 V=', rows[127]['V'])

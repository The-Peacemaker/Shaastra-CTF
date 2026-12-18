import sys
sys.path.insert(0, '.')
from instrument import run_trace
src = open('torsion.bf').read()
inp = 'Shaastra{' + 'A'*22 + '}'
r = run_trace(src, inp, collect={'p','g','~','cmp','branch'})
ev = r['events']
print('out', r['out'], 'steps', r['steps'])
print('---branch events---')
for e in ev:
    if e[0] in ('_','|'):
        print(e)
print('---cmp ! and `---')
for e in ev:
    if e[0] in ('!','`'):
        print(e)
print('---g events all (first 80)---')
gs=[e for e in ev if e[0]=='g']
for e in gs[:80]: print(e)
print('total g', len(gs))
print('---final grid rows 0-4, rows 9-12 cells 1-12---')
g=r['grid']
for y in range(5):
    print(y, ''.join(chr(c) if 32<=c<127 else f'<{c}>' for c in g[y][:40]))
print('row1 buffer ints:', g[1][1:33])
print('row4[0:10]:', g[4][0:10])
print('grid[10][8]', g[10][8], chr(g[10][8]) if 32<=g[10][8]<127 else '')
print('grid[11][4]', g[11][4])

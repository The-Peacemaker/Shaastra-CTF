from instrument import run_trace
src=open('torsion.bf').read()
inp='Shaastra{'+'A'*22+'}'
assert len(inp)==32
r=run_trace(src,inp,collect={'p','g','~','cmp','branch'})
print('out',r['out'],'steps',r['steps'],'input_left',r['input_left'])
ev=r['events']
ps=[e for e in ev if e[0]=='p']
print('total p writes',len(ps))
from collections import Counter,defaultdict
byc=Counter((e[4],e[5]) for e in ps)  # xx,yy
print('distinct cells written',len(byc))
for (xx,yy),n in sorted(byc.items(), key=lambda kv:-kv[1])[:60]:
    vals=[e[6] for e in ps if e[4]==xx and e[5]==yy]
    print(f'cell (x={xx},y={yy}) writes={n} firstvals={vals[:8]}')
print('--- code region writes (y 5..20, x 0..79) ---')
for e in ps:
    step,x,y,xx,yy,v,old=e
    if 5<=yy<=20:
        pass
print('code p events count', sum(1 for e in ps if 5<=e[5]<=20))
for e in ps:
    if 5<=e[5]<=20:
        print(e)

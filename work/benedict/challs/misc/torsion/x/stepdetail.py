import sys
sys.path.insert(0,'.')
from instrument import run_trace
src=open('torsion.bf').read()
inp='Shaastra{'+'A'*22+'}'
# trace steps for iter1 (second iteration, t=1 starts around step 4200?) find step range of 2nd group: group boundaries from p events
r0=run_trace(src,inp,collect={'p'})
ps=[e for e in r0['events'] if e[0]=='p']
evs=[e for e in ps if e[1]>3800 and e[4]==1 and e[5]==4]
print('idx write steps first5:', [e[1] for e in evs[:5]])
a,b = evs[1][1]-120, evs[1][1]+160
print('tracing', a, b)
r=run_trace(src,inp,collect=set(),trace_steps=(a,b))
for e in r['events']:
    _,step,x,y,ch,st,dx,dy,sm=e
    print(f'{step:5d} ({x:2d},{y:2d}) {ch!r:5} st={st} dir=({dx},{dy})')

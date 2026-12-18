from instrument import run_trace
src=open('torsion.bf').read()
inp='Shaastra{'+'A'*22+'}'
import sys
a=int(sys.argv[1]); b=int(sys.argv[2])
r=run_trace(src,inp,collect=set(),trace_steps=(a,b))
for e in r['events']:
    _,step,x,y,ch,st,dx,dy,sm=e
    print(f'{step:5d} ({x:2d},{y:2d}) {ch!r:5} st={st} dir=({dx},{dy})')
print('out',r['out'])

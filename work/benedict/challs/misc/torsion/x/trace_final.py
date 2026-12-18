from instrument import run_trace
src=open('torsion.bf').read()
inp='Shaastra{'+'A'*22+'}'
r=run_trace(src,inp,collect=set(),trace_steps=(49220,49420))
for e in r['events']:
    _,step,x,y,ch,st,dx,dy,sm=e
    if ch!=' ' or step<49260:
        print(f'{step:5d} ({x:2d},{y:2d}) {ch!r:5} st={st} dir=({dx},{dy})')

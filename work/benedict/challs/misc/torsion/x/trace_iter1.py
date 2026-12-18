from instrument import run_trace
src=open('torsion.bf').read()
inp='Shaastra{'+'A'*22+'}'
r=run_trace(src,inp,collect={'p','g'},trace_steps=(4000,4445))
for e in r['events']:
    if e[0]=='step':
        _,step,x,y,ch,st,dx,dy,sm=e
        print(f'{step:5d} ({x:2d},{y:2d}) {ch!r:5} st={st} dir=({dx},{dy}) sm={sm}')
    else:
        print('EVENT',e)

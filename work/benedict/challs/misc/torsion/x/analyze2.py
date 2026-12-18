from instrument import run_trace
src=open('torsion.bf').read()
inp='Shaastra{'+'A'*22+'}'
r=run_trace(src,inp,collect={'p','g','~','cmp','branch'})
ev=r['events']
ps=[e for e in ev if e[0]=='p']
print('total p',len(ps))
print('--- ~ reads ---')
for e in ev:
    if e[0]=='~': print(e)
print('--- writes to code cells (y>=5) ---')
code=[e for e in ps if e[5]>=5]
print('count',len(code))
for e in code[:60]:
    _,step,x,y,xx,yy,v,old=e
    ch=chr(v) if 32<=v<127 else str(v)
    print(f'step {step:6d} from ({x},{y}) -> cell ({xx},{yy}) = {v} ({ch!r})')
print('...last 10...')
for e in code[-10:]:
    _,step,x,y,xx,yy,v,old=e
    print(e)
print('--- writes to row1 buffer: grouped by passes ---')
buf=[e for e in ps if e[5]==1]
print('buf writes',len(buf),'steps',[e[1] for e in buf[:3]],'...',[e[1] for e in buf[-3:]])
# split by gaps
groups=[]; cur=[buf[0]]
for e in buf[1:]:
    if e[1]-cur[-1][1] > 1000:
        groups.append(cur); cur=[e]
    else: cur.append(e)
groups.append(cur)
for gi,g in enumerate(groups):
    print(f'pass {gi}: n={len(g)} steps {g[0][1]}..{g[-1][1]} values first8={[e[6] for e in g[:8]]}')
print('--- reads from rows2/3 tables (g events) ---')
tabs=[e for e in ev if e[0]=='g' and e[5] in (2,3)]
print('count',len(tabs))
for e in tabs[:20]: print(e)
print('...')
for e in tabs[-10:]: print(e)

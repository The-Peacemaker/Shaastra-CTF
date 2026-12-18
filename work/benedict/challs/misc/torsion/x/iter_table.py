from instrument import run_trace
src=open('torsion.bf').read()
inp='Shaastra{'+'A'*22+'}'
r=run_trace(src,inp,collect={'p'})
ps=[e for e in r['events'] if e[0]=='p']
# Determine iteration writes by scanning p events after initial setup (step>3800)
buf=list(inp.encode())
A=137; B=32; D=ord('3'); O='+'; idx=0
rows=[]
# gather p events by target
cur={}
# drive iteration states sequentially: use p events in order; when see g[4][3] write etc.
# simpler: parse events into records by event order; each iteration's output writes order:
# g[4][6]=i, g[4][4]=L, g[4][5]=R, g[4][2]=A_new, g[4][3]=V, buffer[i+1]=V, digit, op, index+1
# collect p events with step>3800 into dict list groups separated by index increment
events=[e for e in ps if e[1]>3800]
groups=[]; g=[]
for e in events:
    g.append(e)
    if e[4]==1 and e[5]==4:  # g[4][1] index increment
        groups.append(g); g=[]
if g: groups.append(g)
print('groups',len(groups))
for t,gr in enumerate(groups[:12]):
    d={}
    for e in gr:
        _,step,x,y,xx,yy,v,old=e
        if (xx,yy)==(4,6): d['i']=v
        if (xx,yy)==(4,4): d['L']=v
        if (xx,yy)==(4,5): d['R']=v
        if (xx,yy)==(4,2): d['Anew']=v
        if (xx,yy)==(4,3): d['Bnew']=v
        if yy==1 and 1<=xx<=32: d['bufcell']=(xx,v)
        if (xx,yy)==(8,10): d['Dnext']=chr(v) if 32<=v<127 else v
        if (xx,yy)==(4,11): d['Onext']=chr(v) if 32<=v<127 else v
        if (xx,yy)==(4,1): d['idxnext']=v
    rows.append((t,d))
    print(t,d)
print('actual buffer after run:', r['grid'][1][1:33])

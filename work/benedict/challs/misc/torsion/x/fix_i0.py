import sys, math
sys.path.insert(0,'.')
from instrument import run_trace
src=open('torsion.bf').read()
def extract(inp):
    r=run_trace(src,inp,collect={'p'})
    ps=[e for e in r['events'] if e[0]=='p']
    evs=[e for e in ps if e[1]>3800]
    groups=[];cur=[]
    for e in evs:
        cur.append(e)
        if e[4]==1 and e[5]==4: groups.append(cur);cur=[]
    rows=[]
    for gr in groups[1:]:
        d={}
        for e in gr:
            _,s,x,y,xx,yy,v,old=e
            if (xx,yy)==(4,4): d['L']=v
            if (xx,yy)==(5,4): d['CUR']=v
            if (xx,yy)==(2,4): d['Anew']=v
            if (xx,yy)==(3,4): d['V']=v
            if (xx,yy)==(8,10): d['Bnext']=v
            if (xx,yy)==(4,11): d['Onext']=v
        rows.append(d)
    Aprev=137;Bprev=51;Oprev=43
    for t,d in enumerate(rows):
        d['t']=t;d['Aprev']=Aprev;d['Bprev']=Bprev;d['Oprev']=Oprev
        Aprev=d['Anew'];Bprev=d['Bnext'];Oprev=d['Onext']
    return rows, r['grid'][1][1:33]
def fmod(a,b): return int(math.fmod(a,b))
for inp in ['Shaastra{'+'A'*22+'}','A'*32]:
    rows,final=extract(inp)
    print('===',inp[:12])
    for t in [0,32,64,96]:
        d=rows[t]
        Bd=d['Bprev']-48; s=1 if d['Oprev']==43 else -1
        # try X candidates: L, prevV, CUR_prev (=rows[t-1].CUR), buf[idx] before (pass input)
        # pass input buf[idx]: for t=32, buf[0] before pass2 = V0=rows[0].V ; for t=0 buf0=inp[0]
        Xpass = inp.encode()[0] if t==0 else rows[t-32]['V']
        for name,X in [('L',d['L']),('Xpass',Xpass),('prevCUR', rows[t-1]['CUR'] if t>0 else None)]:
            if X is None: continue
            inner=X*Bd+s*(d['L']*d['CUR'])
            pred=fmod(inner+d['Anew']+63001,251)
            print(f" t={t} {name}={X} pred={pred} V={d['V']} match={pred==d['V']}")
        print(f"  full d={d}")

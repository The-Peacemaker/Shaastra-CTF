import sys
from trace_torsion import run
src=open('torsion.bf').read()
a='A'*32; b='B'*32; c='Shaastra{'+'A'*22+'}'
# modify run to record coords: quickly reuse with log large, but log stores tuples
oa,sa,ta,ga,la=run(src,a,maxsteps=10**6,log=10**6)
ob,sb,tb,gb,lb=run(src,b,maxsteps=10**6,log=10**6)
ta=[(t[1],t[2],t[3]) for t in ta]; tb=[(t[1],t[2],t[3]) for t in tb]
print('len',len(ta),len(tb),'outputs',repr(oa),repr(ob))
for i,(x,y) in enumerate(zip(ta,tb)):
    if x!=y:
        print('first diff at step',i,x,y); break
else: print('identical trace')
# Also check outputs for c
oc,sc,tc,gc,lc=run(src,c,maxsteps=10**6)
print('c ->',repr(oc),sc)

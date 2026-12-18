import json, time, sys
sys.path.insert(0,'solver')
from z3 import *
data=json.load(open('start.json'))
scores=data['scores']; deal=data['deal']

def test(mode, tactic=None):
    a0=BitVec('a0',64); b0=BitVec('b0',64)
    def step(a,b):
        x=a^(a<<23); nb=x^b^LShR(x,18)^LShR(b,5); return b,nb,nb+b
    if tactic:
        s=Tactic(tactic).solver()
    else:
        s=Solver()
    a,b=a0,b0
    for sc in scores:
        a,b,o=step(a,b); s.add(LShR(o,12)==BitVecVal(sc,64))
    if mode=='scores+deal':
        from recover import bags_from_deal
        for final in bags_from_deal(deal):
            arr=list(range(7))
            for i in range(6,0,-1):
                n=i+1; a,b,o=step(a,b)
                jv=LShR(LShR(o,11)*BitVecVal(n,64),53)
                sel=arr[0]
                for k in range(1,i+1): sel=If(jv==k,arr[k],sel)
                new=list(arr); new[i]=sel
                for p in range(i): new[p]=If(jv==p,arr[i],arr[p])
                arr=new
            for p in range(7): s.add(arr[p]==final[p])
    t=time.time(); r=s.check(); dt=time.time()-t
    print(mode, tactic, r, '%.2fs'%dt)
    if r==sat:
        m=s.model(); seed=m[a0].as_long().to_bytes(8,'little')+m[b0].as_long().to_bytes(8,'little')
        print(' seed', seed.hex())
test('scores')
test('scores+deal')
test('scores+deal','qfbv')

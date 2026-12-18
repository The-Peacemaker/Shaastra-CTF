T2 = "AJMFMOAMLMAEDGNHBACOFPPBKMJCENFJ"
T3 = "MMENLGNMMBAAHMIIIGBPBDBMNLHLKDMN"
print(len(T2), len(T3))
# pad = (79*TB + 2 - TA) mod 251? check A: (79*T3[0]+2-T2[0])%251
def required(inp_bytes):
    # simulate P1/P2 transform, return final buffer (32 ints) as ints (unbounded, may be negative/large)
    buf = list(inp_bytes) + [-1]*(32-len(inp_bytes)) if len(inp_bytes)<=32 else list(inp_bytes[:32])
    # P1: read 32 with idx at (6,4): store buf[idx]
    # Actually input loop: idx starts... initial: `064p` sets (6,4)=0. Loop stores ~ at (6,4)+1.
    # Inputs beyond 32: after idx=32 loop exits (counter==0), remaining input goes to EOF check.
    # Model with inp extended: transform uses current buf values (updated in place)
    A = 137  # (6,4) init? row9: 64g -> (6,4) initially 0 then =1 after first? From trace: g[4][6] first read 0, after setup =1? iter_table first L uses g[4][1]=0?? Let's derive from runs instead.
    return buf

# Instead derive from instrumented runs: extract (buf_before_iteration, L,R, buf_after_next) pairs
import sys
sys.path.insert(0, '.')
from instrument import run_trace
src = open('torsion.bf').read()

def get_iterations(inp):
    r = run_trace(src, inp, collect={'p'})
    ps = [e for e in r['events'] if e[0]=='p']
    # state cells: (4,2)=A_cur? (4,3)=B_cur? (4,4)=L, (4,5)=R, (4,6)=i, (4,1)=idx
    # Within one iteration (from trace_start example), order of p writes:
    # store i (4,6), store L (4,4), buffer[i+1] (via row11 p at (1,4)), Dnext (8,10), Onext (4,11), idx (4,1)
    # plus A/B updates?? From iter_table groups: Anew at (4,2), Bnew at (4,3) also written.
    # Here just list all p events in order with step>3800 and group by idx increment at (4,1)?? idx cell is (x=1,y=4)
    evs = [e for e in ps if e[1] > 3800]
    groups=[]; cur=[]
    for e in evs:
        cur.append(e)
        # idx increment write: target (1,4)
        if e[4]==1 and e[5]==4:
            groups.append(cur); cur=[]
    if cur: groups.append(cur)
    return r, groups

for inp in ['Shaastra{'+'A'*22+'}', 'B'*32]:
    r, groups = get_iterations(inp)
    print('=== inp', inp[:20], 'groups', len(groups))
    for gi, gr in enumerate(groups[:6]):
        print(f'--- group {gi} n={len(gr)} ---')
        for e in gr:
            _,step,x,y,xx,yy,v,old=e
            print(f'  step{step} from({x},{y}) -> ({xx},{yy}) = {v} (old {old})')
    print('final buf', r['grid'][1][1:33])

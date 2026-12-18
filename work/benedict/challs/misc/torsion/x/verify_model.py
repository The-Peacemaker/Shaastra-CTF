import sys
sys.path.insert(0,'.')
from instrument import run_trace
src=open('torsion.bf').read()

def fmod(a,b):
    import math
    return int(math.fmod(a,b)) if b else 0

def transform(inp_bytes):
    buf = list(inp_bytes[:32])
    while len(buf)<32: buf.append(-1)
    # undo initial P1 buffer: run_trace final includes transforms; initial buf is inp padded -1
    A=137  # (2,4) init, updated after each iter to Anew
    B=51   # (8,10) initial chr '3' =51
    O=43   # (4,11) initial '+' =43
    for idx in range(32):
        L = buf[idx]
        R = buf[idx+1] if idx+1<32 else -1  # g[4][32]?? (32,1) is buffer[32]; for idx=31, R=buf[32]=input[32] or -1
        # Actually R = g[1][idx+2]?? trace: (idx+1)+1 -> position idx+2 in x coords => buf index idx+1 (since buf x=1 is idx0)
        # For idx=0: R = buf[1] (x=2) correct.
        # Befunge part1 (row10 backwards): V = L*125 + A ; V = V (op) (const) with op from previous O, const depends on B
        # Compute with prev B,O:
        V = L*125 + A
        # const C = (something with B): from trace: ... % 79 then +/- then %251 via digit D?
        # digit: B%9 -> grid[4][6]?? Wait: Bnext digit written to (8,10) as chr(48+((V%9)+7)%9?) Hmm.
        # Let's instead compute Vnext directly via formula for const from B:
        # Row11 forward const computation (after V/L*125+A): 99*5+...+7*... = 63001? plus A*(?)...
        # Easier: derive C such that V = (L*125+A) OP C  where OP is prev O, and C = ??
        # From data: B=51,O='+': V=76323, base=13249, so C=63074? 13249+63074=76323. 63074 = ?
        # Next: base for idx1: L=19,A=73 => 2448. V=163. OP='-' => 2448-2285=163 => C=2285.
        # So C depends on B and maybe A? B still 51? No Dnext/Onext updated at END of iter0: B becomes '2'=50-digit value 2? Wait cell (8,10) holds ASCII digit; its numeric digit value = v-48.
        # In next iter, '3g' in row10 reads cell (4,3)?? Hmm confusion: row10 '3g' reads (3,10)?? g pops y=3,x=?? Actually sequence reversed: ... '3g42%...' Let's not guess; fit C(B_prev_digit, O_prev).
        break
    return buf

# Empirical: extract per-idx (L,R,Aprev,Bprev_char,Oprev, V, Anew, Dnext_char, Onext) from trace p-events
def extract(inp):
    r=run_trace(src,inp,collect={'p'})
    ps=[e for e in r['events'] if e[0]=='p']
    # state before loop: A0=137 at (2,4); B0 char at (8,10)='3'(51); O0 at (4,11)='+'(43)
    Aprev=137; Bprev=51; Oprev=43
    out=[]
    # group by (1,4) idx increment writes after step>3800
    evs=[e for e in ps if e[1]>3800]
    groups=[]; cur=[]
    for e in evs:
        cur.append(e)
        if e[4]==1 and e[5]==4:
            groups.append(cur); cur=[]
    # groups[0] is init idx=0 write only; real iters groups[1:]
    for gi,gr in enumerate(groups[1:33]):
        d={}
        for e in gr:
            _,step,x,y,xx,yy,v,old=e
            if (xx,yy)==(4,4): d['L']=v
            if (xx,yy)==(5,4): d['R']=v
            if (xx,yy)==(2,4): d['Anew']=v
            if (xx,yy)==(3,4): d['V']=v
            if (xx,yy)==(8,10): d['Bnext']=v
            if (xx,yy)==(4,11): d['Onext']=v
            if yy==1 and 1<=xx<=32: d['bufidx']=xx; d['bufval']=v
        d['idx']=gi; d['Aprev']=Aprev; d['Bprev']=Bprev; d['Oprev']=Oprev
        out.append(d)
        Aprev=d.get('Anew',Aprev); Bprev=d.get('Bnext',Bprev); Oprev=d.get('Onext',Oprev)
    return out, r['grid'][1][1:33]

for inp in ['Shaastra{'+'A'*22+'}', 'B'*32, 'x'*32]:
    rows, final = extract(inp)
    print('===', inp[:12])
    for row in rows[:8]:
        L=row['L']; A=row['Aprev']; V=row['V']; B=row['Bprev']; O=row['Oprev']
        base = L*125 + A
        # C implied
        if O==43: C = V-base
        elif O==45: C = base-V
        else: C=None
        print(f"idx{row['idx']} L={L} R={row['R']} Aprev={A} base={base} Oprev={chr(O)} V={V} C={C} bufval={row.get('bufval')} Anew={row['Anew']} Bnext={row['Bnext']}({chr(row['Bnext'])}) Onext={chr(row['Onext'])}")
        # check Anew formula guess: ?
        print(f"   Anew check: V%251={(V%251)} fmodV251={fmod(V,251)}  (V%251)+? Anew={row['Anew']}")
    print('final match first8?', final[:8]==[r['bufval'] for r in rows[:8]])

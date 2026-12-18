import math, random
W,H=80,25
def load(src):
    g=[[32]*W for _ in range(H)]
    for y,line in enumerate(src.split('\n')[:H]):
        for x,c in enumerate(line[:W]): g[y][x]=ord(c)
    return g
def run(src, inp, maxsteps=10**8, log=None):
    g=load(src); st=[]; x=y=0; dx,dy=1,0; sm=False
    inp=list(inp.encode()); out=[]
    pop=lambda: st.pop() if st else 0
    trace=[]
    for step in range(maxsteps):
        c=g[y][x]
        if log is not None and len(trace)<log: trace.append((step,x,y,chr(c) if 32<=c<127 else c,list(st[-6:]),dx,dy,sm))
        if sm:
            if c==34: sm=False
            else: st.append(c)
        else:
            ch=chr(c) if 0<=c<0x110000 else ' '
            if ch.isdigit(): st.append(c-48)
            elif ch=='+': b,a=pop(),pop(); st.append(a+b)
            elif ch=='-': b,a=pop(),pop(); st.append(a-b)
            elif ch=='*': b,a=pop(),pop(); st.append(a*b)
            elif ch=='/': b,a=pop(),pop(); st.append(int(a/b) if b else 0)
            elif ch=='%': b,a=pop(),pop(); st.append(int(math.fmod(a,b)) if b else 0)
            elif ch=='!': st.append(int(pop()==0))
            elif ch=='`': b,a=pop(),pop(); st.append(int(a>b))
            elif ch in '><^v?':
                if ch=='?': ch=random.choice('><^v')
                dx,dy={'>':(1,0),'<':(-1,0),'^':(0,-1),'v':(0,1)}[ch]
            elif ch=='_': dx,dy=((1,0) if pop()==0 else (-1,0))
            elif ch=='|': dx,dy=((0,1) if pop()==0 else (0,-1))
            elif ch=='"': sm=True
            elif ch==':': v=pop(); st += [v,v]
            elif ch=='\\': b,a=pop(),pop(); st += [b,a]
            elif ch=='$': pop()
            elif ch=='.': out.append(str(pop())+' ')
            elif ch==',': out.append(chr(pop()%0x110000))
            elif ch=='#': x,y=(x+dx)%W,(y+dy)%H
            elif ch=='g':
                yy,xx=pop(),pop(); st.append(g[yy][xx] if 0<=xx<W and 0<=yy<H else 0)
            elif ch=='p':
                yy,xx,v=pop(),pop(),pop()
                if 0<=xx<W and 0<=yy<H: g[yy][xx]=v
            elif ch=='&':
                s=''
                while inp and chr(inp[0]).isspace(): inp.pop(0)
                while inp and chr(inp[0]).isdigit(): s+=chr(inp.pop(0))
                st.append(int(s) if s else -1)
            elif ch=='~': st.append(inp.pop(0) if inp else -1)
            elif ch=='@': return ''.join(out), step, trace, g, inp
        x,y=(x+dx)%W,(y+dy)%H
    raise RuntimeError('step limit')
if __name__=='__main__':
    src=open('torsion.bf').read()
    tests=['','A','Shaastra{}','Shaastra{test}','Shaastra{'+'A'*20+'}','Shaastra{'+'A'*100+'}','B'*18,'C'*18,'D'*18]
    for t in tests:
        o,s,_,_,left=run(src,t, maxsteps=2000000)
        print(len(t), repr(t[:30]), '->',repr(o),'steps',s,'left',len(left))

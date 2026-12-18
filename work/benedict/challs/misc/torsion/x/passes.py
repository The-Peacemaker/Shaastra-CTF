import sys
sys.path.insert(0,'.')
from instrument import run_trace
src=open('torsion.bf').read()
def get_groups(inp):
    r=run_trace(src,inp,collect={'p'})
    ps=[e for e in r['events'] if e[0]=='p']
    evs=[e for e in ps if e[1]>3800]
    groups=[]; cur=[]
    for e in evs:
        cur.append(e)
        if e[4]==1 and e[5]==4:
            groups.append(cur); cur=[]
    rows=[]
    for gr in groups[1:]:
        d={}
        for e in gr:
            _,step,x,y,xx,yy,v,old=e
            if (xx,yy)==(4,4): d['L']=v
            if (xx,yy)==(5,4): d['R']=v
            if (xx,yy)==(2,4): d['Anew']=v
            if (xx,yy)==(3,4): d['V']=v
            if (xx,yy)==(8,10): d['Bnext']=v
            if (xx,yy)==(4,11): d['Onext']=v
            if yy==1 and 1<=xx<=32: d['bufx']=xx; d['bufval']=v
            if (xx,yy)==(6,4): d['i']=v
            if (xx,yy)==(1,4): d['idxnext']=v
        rows.append(d)
    return rows, r

inputs = {
 'A32': 'A'*32,
 'B32': 'B'*32,
 'flagA': 'Shaastra{'+'A'*22+'}',
 'seq': ''.join(chr(65+i%26) for i in range(32)),
}
allrows={}
for name,inp in inputs.items():
    rows,r = get_groups(inp)
    allrows[name]=rows
    print(name, 'iters', len(rows), 'finalbuf0-7', r['grid'][1][1:9])
    # sequence of bufval per iter (transform output), check passes: buf x cycles?
    print(' buf x seq first40:', [row.get('bufx') for row in rows[:40]])
    print(' i seq first40:', [row.get('i') for row in rows[:40]])
    print(' V first10:', [row.get('V') for row in rows[:10]])
    print(' Anew first10:', [row.get('Anew') for row in rows[:10]])
    print()
# compare Anew/Bnext/Onext sequences across inputs (are they input-independent?)
names=list(allrows)
for key in ['Anew','Bnext','Onext']:
    seqs={n:[row.get(key) for row in allrows[n]] for n in names}
    print(key, 'A32==B32?', seqs['A32']==seqs['B32'], 'A32==flagA?', seqs['A32']==seqs['flagA'])
    print('  A32 first12', seqs['A32'][:12])
    print('  B32 first12', seqs['B32'][:12])

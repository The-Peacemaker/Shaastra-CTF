exec(open('solve_torsion.py').read().split('# Verify with fast forward')[0])
# recompute with corrected i0 for all passes? just forward correct flag through fast model step by step
buf=list(b"Shaastra{s3lf_r3wr1t1ng_0pc0d3s}")
d=3; sign=1; Bprev=None
for n in range(128):
    it=n%32
    L=buf[it-1] if it>0 else buf[31]; R=buf[(it+1)%32]; C=buf[it]
    if Bprev is not None:
        d=(Bprev%9)+1; sign=-1 if Bprev%2 else 1
    B=(d*C+sign*L*R+Anew_seq[n]+63001)%251
    buf[it]=B; Bprev=B
    if (n+1)%32==0:
        print('after pass',n//32,buf)
print('targets match',buf==targets)

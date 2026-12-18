import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent/"x"))
from quorum import gmul, ginv, poly_eval

def gf_div(a,b):
    return gmul(a, ginv(b)) if b else None

for x in [2,5]:
    print(f"x={x} x^2_gmul={gmul(x,x)}")

# Matrix M rows for x=2,5 cols a,b : [[2, 2^2],[5,5^2]]
M=[[2, gmul(2,2)],[5, gmul(5,5)]]
print("M",M)
# inverse of 2x2 over GF(256): det = m00*m11 ^ m01*m10 (char2 minus=plus)
det = gmul(M[0][0],M[1][1]) ^ gmul(M[0][1],M[1][0])
print("det",det, "inv det", ginv(det))
dinv=ginv(det)
Minv=[[gmul(M[1][1],dinv), gmul(M[0][1],dinv)],
      [gmul(M[1][0],dinv), gmul(M[0][0],dinv)]]
print("Minv",Minv)
# verify M*Minv=I
for i in range(2):
    row=[]
    for j in range(2):
        v=0
        for k in range(2):
            v ^= gmul(M[i][k], Minv[k][j])
        row.append(v)
    print("row",i,row)

# [a;b] = Minv*[y2^K ; y5^K] = Minv*[y2;y5] ^ K * Minv*[1;1]
alpha = Minv[0][0] ^ Minv[0][1]  # coeff? careful: (Minv*[1;1])[0]=Minv00*1 ^ Minv01*1
beta  = Minv[1][0] ^ Minv[1][1]
print("alpha (a per K)",alpha,"beta (b per K)",beta)

# Validate against a brute random deal using quorum.deal? deal is per 32-byte key random coeffs nonzero.
from quorum import deal
import os, random
random.seed(1)
key=bytes(range(32))
shares=deal(key)  # uses secrets, unknown coeffs, but we can brute a,b per byte from shares 2,5 and candidate Ktrue
for byte_idx in [0,1]:
    y2=shares[2][byte_idx]; y5=shares[5][byte_idx]; K=key[byte_idx]
    a0 = gmul(Minv[0][0],y2) ^ gmul(Minv[0][1],y5)
    b0 = gmul(Minv[1][0],y2) ^ gmul(Minv[1][1],y5)
    a = a0 ^ gmul(alpha,K)
    b = b0 ^ gmul(beta,K)
    print(f"byte{byte_idx} K={K} y2={y2} y5={y5} -> a={a} b={b} nonzero={a!=0 and b!=0}")
    # verify poly
    print("  check y2", poly_eval([K,a,b],2), "y5", poly_eval([K,a,b],5))
    # K values giving a=0 / b=0
    Ka = gf_div(a0,alpha) if alpha else None
    Kb = gf_div(b0,beta) if beta else None
    print("  K_excl_a0",Ka,"K_excl_b0",Kb)
    # brute possible Ks
    poss=[]
    for Kcand in range(256):
        aa=a0 ^ gmul(alpha,Kcand); bb=b0 ^ gmul(beta,Kcand)
        if aa!=0 and bb!=0:
            poss.append(Kcand)
    print("  poss count",len(poss),"excluded",[k for k in range(256) if k not in poss])

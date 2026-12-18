import sys, pathlib, os, random
sys.path.insert(0, str(pathlib.Path(__file__).parent/"x"))
import ctaes

print("SBOX[:16]", [hex(x) for x in ctaes.SBOX[:16]])
print("SBOX is permutation?", len(set(ctaes.SBOX))==256)
# check affine: S(x) = L(x)^0x63 where L linear over GF2 bits: S(x)^S(0) should be linear: L(a^b)=L(a)^L(b)
def L(x): return ctaes.sbox(x) ^ ctaes.sbox(0)
ok=all(L(a^b)==(L(a)^L(b)) for a in range(256) for b in range(256))
print("S-box affine part linear?", ok, "S(0)=", hex(ctaes.sbox(0)))

def enc(block, key):
    return ctaes.encrypt_block(block, ctaes.expand_key(key))

random.seed(0)
keys=[bytes(16), bytes(range(16)), os.urandom(16)]
blocks=[bytes(16), bytes(range(16)), os.urandom(16), os.urandom(16)]
for ki,k in enumerate(keys):
    # affine test E(a)^E(b)^E(c) == E(a^b^c)
    a,b,c = blocks[1],blocks[2],blocks[3]
    lhs = bytes(x^y^z for x,y,z in zip(enc(a,k),enc(b,k),enc(c,k)))
    rhs = enc(bytes(x^y^z for x,y,z in zip(a,b,c)), k)
    print(f"key{ki} affine3test", lhs==rhs)
    # differences
    diff = bytes(x^y for x,y in zip(enc(a,k), enc(b,k)))
    print(f"key{ki} diff a^b", diff.hex())

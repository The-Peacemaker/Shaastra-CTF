import sys
sys.path.insert(0,'.')
from befunge import run
src=open('torsion.bf').read()
flag="Shaastra{s3lf_r3wr1t1ng_0pc0d3s}"
print(len(flag), repr(run(src,flag,maxsteps=2000000)))

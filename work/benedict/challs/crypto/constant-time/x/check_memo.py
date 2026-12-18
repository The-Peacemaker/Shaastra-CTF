import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ctaes
BASE = pathlib.Path(__file__).parent
pt = (BASE/'memo.txt').read_bytes()
ct = (BASE/'memo.txt.enc').read_bytes()
n = 16 - len(pt)%16
ptp = pt + bytes([n])*n
print('pt len', len(pt), 'padded', len(ptp), 'ct', len(ct), 'pad', n)
for i in range(0, len(ptp), 16):
    print(i//16, ptp[i:i+16])

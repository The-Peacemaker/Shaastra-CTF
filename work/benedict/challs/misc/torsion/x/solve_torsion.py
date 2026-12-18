"""Solve torsion.bf by inverting the 4-pass iteration modulo 251."""
import sys

src = open('torsion.bf').read()
grid_lines = src.split('\n')
def grid_val(x, y):
    line = grid_lines[y] if y < len(grid_lines) else ''
    return ord(line[x]) if x < len(line) else 32

row2 = ''.join(chr(grid_val(x, 2)) for x in range(1, 33))
row3 = ''.join(chr(grid_val(x, 3)) for x in range(1, 33))
targets = [16 * (ord(row2[i]) - 65) + (ord(row3[i]) - 65) for i in range(32)]
print('row2', row2)
print('row3', row3)
print('targets', targets)

MOD = 251

# Precompute Anew sequence (depends only on A, it, q and static grid lookup)
Anew_seq = []
A = 137
seen_first = []
for n in range(128):
    it = n % 32
    q = n // 32
    M1 = (A + 3 * it + q) % 79
    r = A % 3
    Yrow = 6 if r == 0 else (7 if r == 1 else 9)
    G = grid_val(M1, Yrow)
    Anew = (7 * A + G) % MOD
    Anew_seq.append(Anew)
    if n < 8:
        seen_first.append(Anew)
    A = Anew
print('Anew first8 (expect 73,41,148,64,229,129,182,...):', seen_first)


def forward(buf_init):
    buf = list(buf_init)
    d = 3
    sign = 1
    Bprev = None
    for n in range(128):
        it = n % 32
        L = buf[it - 1] if it > 0 else buf[31]
        R = buf[(it + 1) % 32]
        C = buf[it]
        if Bprev is not None:
            d = (Bprev % 9) + 1
            sign = -1 if (Bprev % 2) else 1
        const = Anew_seq[n] + 63001
        B = (d * C + sign * L * R + const) % MOD
        buf[it] = B
        Bprev = B
    return buf


def invert_pass(Y, n_start):
    """Y = output vector (32 values), n_start = first global iteration index of this pass.
    Returns X = input vector to this pass."""
    consts = [Anew_seq[n_start + i] + 63001 for i in range(32)]
    X = [None] * 32

    def ds_from_prev(prevB):
        return (prevB % 9) + 1, (-1 if (prevB % 2) else 1)

    # i = 31: R = Y0, L = Y30, C = X31, d/sign from Y30
    d31, s31 = ds_from_prev(Y[30])
    X[31] = ((Y[31] - consts[31] - s31 * Y[30] * Y[0]) * pow(d31, -1, MOD)) % MOD
    # i = 30 .. 1: R = X[i+1], L = Y[i-1], d/sign from Y[i-1] (for i>=1; note for i=1 prev is Y0)
    for i in range(30, 0, -1):
        d, s = ds_from_prev(Y[i - 1])
        X[i] = ((Y[i] - consts[i] - s * Y[i - 1] * X[i + 1]) * pow(d, -1, MOD)) % MOD
    # i = 0: prev B = X31, L = X31, R = X1, C = X0
    d0, s0 = ds_from_prev(X[31])
    X[0] = ((Y[0] - consts[0] - s0 * X[31] * X[1]) * pow(d0, -1, MOD)) % MOD
    return X


# Invert pass3 (n=96), pass2 (n=64), pass1 (n=32), pass0 (n=0)
T = targets
P2 = invert_pass(T, 96)
P1 = invert_pass(P2, 64)
P0 = invert_pass(P1, 32)
S = invert_pass(P0, 0)
print('pass2 outputs:', P2)
print('pass1 outputs:', P1)
print('pass0 outputs:', P0)
print('recovered S:', S)
try:
    flag = bytes(S).decode()
except Exception as e:
    flag = repr(bytes(S))
print('flag candidate:', flag)

# Verify with fast forward
fwd = forward(S)
print('fast forward == targets:', fwd == targets)
if fwd != targets:
    print('fwd:', fwd)

# Verify with original interpreter
sys.path.insert(0, '.')
from befunge import run
out = run(src, flag, maxsteps=2000000)
print('befunge run output:', repr(out))

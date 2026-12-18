#!/usr/bin/env python3
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "x"))
import ctaes

BASE = pathlib.Path(__file__).parent / "x"
memo_pt_raw = (BASE / "memo.txt").read_bytes()
memo_ct = (BASE / "memo.txt.enc").read_bytes()
vault_ct = (BASE / "vault.txt.enc").read_bytes()

# PKCS#7-pad memo exactly like encrypt_ecb()
n = 16 - len(memo_pt_raw) % 16
memo_pt = memo_pt_raw + bytes([n]) * n
assert len(memo_pt) == len(memo_ct) and len(memo_pt) % 16 == 0

def enc_block(block: bytes, rk) -> int:
    return int.from_bytes(ctaes.encrypt_block(block, rk), "big")

# --- Linear part M, measured with a dummy all-zero key ---
# E_K(P) = M(P) XOR C_K, and M does not depend on K.
dummy_rk = ctaes.expand_key(bytes(16))
e0 = enc_block(bytes(16), dummy_rk)          # = C_dummy (since M(0)=0)
columns = []                                  # columns[p] = M(e_p), p = bit position (LSB=0)
for p in range(128):
    basis = (1 << p).to_bytes(16, "big")
    columns.append(enc_block(basis, dummy_rk) ^ e0)

def apply_m(v: int) -> int:
    r = 0
    p = 0
    while v:
        if v & 1:
            r ^= columns[p]
        v >>= 1
        p += 1
    return r

# --- Build a solver for M(x)=y via a GF(2) linear basis on (output, input) pairs ---
basis_for_pivot = {}  # highest_bit -> (out_vec, in_vec)
for p in range(128):
    out, inp = columns[p], (1 << p)
    while out:
        piv = out.bit_length() - 1
        if piv in basis_for_pivot:
            bout, binp = basis_for_pivot[piv]
            out ^= bout
            inp ^= binp
        else:
            basis_for_pivot[piv] = (out, inp)
            break
print("basis pivots built:", len(basis_for_pivot))
assert len(basis_for_pivot) == 128  # M is invertible

def solve_m(y: int) -> int:
    x = 0
    while y:
        piv = y.bit_length() - 1
        bout, binp = basis_for_pivot[piv]
        y ^= bout
        x ^= binp
    return x

# sanity: M inverse works on random-ish values under the dummy key
assert solve_m(apply_m(0x0123456789abcdef0123456789abcdef)) == 0x0123456789abcdef0123456789abcdef

# --- Real key's constant C_real, from EVERY memo block (must all agree) ---
consts = set()
for i in range(0, len(memo_pt), 16):
    p_int = int.from_bytes(memo_pt[i:i+16], "big")
    c_int = int.from_bytes(memo_ct[i:i+16], "big")
    consts.add(apply_m(p_int) ^ c_int)
print("distinct C_real values from memo blocks:", len(consts))
assert len(consts) == 1
c_real = next(iter(consts))

# --- Decrypt vault: Q = M^{-1}(V xor C_real) ---
out = b""
for i in range(0, len(vault_ct), 16):
    v_int = int.from_bytes(vault_ct[i:i+16], "big")
    q_int = solve_m(v_int ^ c_real)
    out += q_int.to_bytes(16, "big")

# strip PKCS#7
pad = out[-1]
print("vault pad byte:", pad)
out = out[:-pad]
print(repr(out))
print(out.decode())

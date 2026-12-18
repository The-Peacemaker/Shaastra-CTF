#!/usr/bin/env python3
"""Constant-Time AES solve.

The fake S-box is S(x) = Affine(x) = L(x) ^ 0x63 with L GF(2)-linear,
because the GF inversion step was removed.  Every other AES operation
(AddRoundKey, ShiftRows, MixColumns, and the affine SubWord in key
expansion) is also affine over GF(2).  Hence for a fixed key K:

    E_K(P) = M(P) ^ C_K

where M is a fixed 128x128 GF(2) matrix that does NOT depend on K, and
C_K (= E_K(0)) is the only key-dependent part.

So: measure M with a dummy key, recover C_K from the known memo
plaintext/ciphertext pair, invert M, and decrypt the vault blocks.
"""
import pathlib

import ctaes  # provided challenge module, same folder as this script

BASE = pathlib.Path(__file__).parent
memo_pt_raw = (BASE / "memo.txt").read_bytes()
memo_ct = (BASE / "memo.txt.enc").read_bytes()
vault_ct = (BASE / "vault.txt.enc").read_bytes()

# PKCS#7-pad the memo exactly like ctaes.encrypt_ecb()
n = 16 - len(memo_pt_raw) % 16
memo_pt = memo_pt_raw + bytes([n]) * n
assert len(memo_pt) == len(memo_ct) and len(memo_pt) % 16 == 0


def enc_block(block: bytes, rk) -> int:
    return int.from_bytes(ctaes.encrypt_block(block, rk), "big")


# --- 1. Linear part M, measured with a dummy all-zero key ---
dummy_rk = ctaes.expand_key(bytes(16))
e0 = enc_block(bytes(16), dummy_rk)  # C_dummy, because M(0) = 0
columns = []  # columns[p] = M(e_p), p = bit position in the 128-bit block int
for p in range(128):
    basis = (1 << p).to_bytes(16, "big")
    columns.append(enc_block(basis, dummy_rk) ^ e0)


def apply_m(v: int) -> int:
    r, p = 0, 0
    while v:
        if v & 1:
            r ^= columns[p]
        v >>= 1
        p += 1
    return r


# --- 2. Invert M with a GF(2) linear basis over (output, input) pairs ---
basis_for_pivot = {}  # highest set bit -> (out_vec, in_vec) with M(in_vec) = out_vec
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
assert len(basis_for_pivot) == 128  # M is invertible


def solve_m(y: int) -> int:
    x = 0
    while y:
        piv = y.bit_length() - 1
        bout, binp = basis_for_pivot[piv]
        y ^= bout
        x ^= binp
    return x


# sanity: the inverse really undoes M
assert solve_m(apply_m(0x0123456789ABCDEF0123456789ABCDEF)) == 0x0123456789ABCDEF0123456789ABCDEF

# --- 3. Real key's constant C_real from the known memo (all 11 blocks must agree) ---
consts = set()
for i in range(0, len(memo_pt), 16):
    p_int = int.from_bytes(memo_pt[i:i + 16], "big")
    c_int = int.from_bytes(memo_ct[i:i + 16], "big")
    consts.add(apply_m(p_int) ^ c_int)
print("distinct C_real values from memo blocks:", len(consts))
assert len(consts) == 1
c_real = next(iter(consts))

# --- 4. Decrypt the vault: Q = M^{-1}(V ^ C_real), then strip PKCS#7 ---
out = b""
for i in range(0, len(vault_ct), 16):
    v_int = int.from_bytes(vault_ct[i:i + 16], "big")
    out += solve_m(v_int ^ c_real).to_bytes(16, "big")
out = out[:-out[-1]]
print(out.decode())

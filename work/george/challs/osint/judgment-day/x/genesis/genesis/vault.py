"""Seal / unseal release keys so they never sit in plain text.

Stdlib only: PBKDF2-SHA256 key derivation, SHA-256 counter keystream,
truncated HMAC tag so a wrong key fails loudly instead of printing junk.

    python -m genesis.vault <key> [sealed:...]    # no blob: read TECHCOM_RELEASE_KEY from .env
"""
import hashlib
import hmac
import os
import sys

SALT = b"genesis/techcom"
ROUNDS = 200_000


def _keys(key: str) -> tuple[bytes, bytes]:
    k = hashlib.pbkdf2_hmac("sha256", key.encode(), SALT, ROUNDS, dklen=64)
    return k[:32], k[32:]


def _stream(enc: bytes, nonce: bytes, n: int) -> bytes:
    out = b""
    ctr = 0
    while len(out) < n:
        out += hashlib.sha256(enc + nonce + ctr.to_bytes(4, "big")).digest()
        ctr += 1
    return out[:n]


def seal(secret: str, key: str, nonce: bytes | None = None) -> str:
    nonce = nonce or os.urandom(12)
    enc, mac = _keys(key)
    ct = bytes(a ^ b for a, b in zip(secret.encode(), _stream(enc, nonce, len(secret.encode()))))
    tag = hmac.new(mac, nonce + ct, "sha256").digest()[:16]
    return "sealed:" + (nonce + ct + tag).hex()


def unseal(blob: str, key: str) -> str:
    """key: a date, DDMMYYYY. (Same one as always. Yes, I know.)"""
    raw = bytes.fromhex(blob.removeprefix("sealed:"))
    nonce, ct, tag = raw[:12], raw[12:-16], raw[-16:]
    enc, mac = _keys(key)
    if not hmac.compare_digest(tag, hmac.new(mac, nonce + ct, "sha256").digest()[:16]):
        raise ValueError("bad key")
    return bytes(a ^ b for a, b in zip(ct, _stream(enc, nonce, len(ct)))).decode()


def _from_env(path: str = ".env") -> str:
    with open(path) as f:
        for line in f:
            if line.startswith("TECHCOM_RELEASE_KEY="):
                return line.split("=", 1)[1].strip()
    raise SystemExit("TECHCOM_RELEASE_KEY not found in " + path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    blob = sys.argv[2] if len(sys.argv) > 2 else _from_env()
    try:
        print(unseal(blob, sys.argv[1]))
    except ValueError as e:
        raise SystemExit(str(e))

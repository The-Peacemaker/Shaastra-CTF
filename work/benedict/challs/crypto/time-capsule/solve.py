import hashlib, struct, time
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
raw = open(r"scratch/challs/crypto/time-capsule/x/capsule.bin","rb").read()
iv, ct = raw[:16], raw[16:]
centers = [1795889820, 1795909620]  # 23:47 IST, 23:47 UTC on 2026-11-28
found=False
for c in centers:
    base = c*1000
    for delta in range(-5*60*1000, 5*60*1000):
        ms = base + delta
        key = hashlib.sha256(str(ms).encode()).digest()[:16]
        pt = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
        if pt.startswith(b"Shaastra{") or b"Shaastra{" in pt:
            try:
                p = unpad(pt,16)
                print("FOUND", ms, p)
                found=True
                break
            except Exception:
                pass
    if found: break
if not found: print("not found")

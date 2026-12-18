# Shaastra CTF Writeup - Time Capsule

> **Event:** Shaastra CTF Prelims Round 2  
> **Date solved:** 18 December 2026  
> **Challenge:** crypto / Time Capsule (50 pts)  
> **Files:** `capsule.py`, `capsule.bin`, `note.txt`  
> **Flag:** `Shaastra{time.is.not.a.secret.key.2b9f}`

## Challenge description (as given)

> Arjun built a time-capsule app that needs no password: "the key is the moment you seal it". He sealed a message for his future self and left a note on his desk. Open it ten years early.
>
> Flag format: `Shaastra{...}` (case-sensitive)

## Step 1 - Read the sealing code

`capsule.py` derives the AES-128-CBC key from the current millisecond timestamp:

```python
moment = time.time_ns() // 1_000_000          # Unix time in milliseconds
key = hashlib.sha256(str(moment).encode()).digest()[:16]
iv = os.urandom(16)
ct = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(message, 16))
open(out, "wb").write(iv + ct)
```

The ciphertext is `iv || ciphertext`, with the IV in the first 16 bytes.

## Step 2 - Bound the search window

`note.txt` says the capsule was sealed on **28 Nov 2026 at 11:47 PM** in Chennai (IST, UTC+5:30):

```text
Sealed the capsule backstage right after the Shaastra closing ceremony -
28 Nov 2026, the clock on my phone said 11:47 PM. Not opening it till 2036!
                                                            - Arjun, Chennai
```

That gives only a one-minute window = 60,000 candidate milliseconds.

## Step 3 - Search timestamps and verify padding

```python
import hashlib
from datetime import datetime, timezone, timedelta
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

raw = open("capsule.bin", "rb").read()
iv, ct = raw[:16], raw[16:]

ist = timezone(timedelta(hours=5, minutes=30))
start_ms = int(datetime(2026, 11, 28, 23, 47, 0, tzinfo=ist).timestamp() * 1000)

for moment in range(start_ms, start_ms + 60_000):
    key = hashlib.sha256(str(moment).encode()).digest()[:16]
    pt = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
    try:
        pt = unpad(pt, 16)
    except ValueError:
        continue
    if b"Shaastra{" in pt:
        print("moment:", moment)
        print(pt.decode())
        break
```

The matching timestamp was `1795889870721` = **2026-11-28 23:47:50.721 IST**.

## Result

```text
Dear future me,
if you are reading this, the capsule worked. the code to claim the prize is
Shaastra{time.is.not.a.secret.key.2b9f}
- A
```

## Lesson

Hashing a predictable value with SHA-256 does not add entropy. The key space collapsed from 2^128 to 60,000 candidates. Use `secrets.token_bytes(16)` or `os.urandom(16)` for encryption keys; if a password must be used, use a slow KDF (Argon2id/scrypt) with a random salt.

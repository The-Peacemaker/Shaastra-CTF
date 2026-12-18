#!/usr/bin/env python3
"""Self-test for the scripts in this folder. Run from anywhere:

    python scripts/selftest.py

Uses only temporary files; exits non-zero if any check fails.
"""
import base64
import hashlib
import io
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
TMP = Path(tempfile.mkdtemp(prefix="ctf-selftest-"))
results = []


def run(script, *args, input_text=None):
    cmd = [sys.executable, str(SCRIPTS / script), *map(str, args)]
    return subprocess.run(cmd, input=input_text, capture_output=True, text=True)


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if (detail and not cond) else ""))


try:
    # ---------------- decode.py ----------------
    p = run("decode.py", "--b64", "c2hhYXN0cmE=")
    check("decode b64", p.stdout.strip() == "shaastra", p.stdout + p.stderr)
    p = run("decode.py", "--b64", "--encode", "shaastra")
    check("encode b64", p.stdout.strip() == "c2hhYXN0cmE=", p.stdout + p.stderr)
    p = run("decode.py", "--hex", "666c61677b746573747d")
    check("decode hex", p.stdout.strip() == "flag{test}", p.stdout + p.stderr)
    p = run("decode.py", "--hex", "--encode", "flag{test}")
    check("encode hex", p.stdout.strip() == "666c61677b746573747d", p.stdout + p.stderr)
    p = run("decode.py", "--rot13", "synt{grfg}")
    check("decode rot13", p.stdout.strip() == "flag{test}", p.stdout + p.stderr)
    p = run("decode.py", "--atbash", "--encode", "flag{test}")
    p2 = run("decode.py", "--atbash", p.stdout.strip())
    check("atbash roundtrip", p2.stdout.strip() == "flag{test}", p.stdout + " | " + p2.stdout)
    p = run("decode.py", "--binary", " ".join(format(b, "08b") for b in b"Hi"))
    check("decode binary", p.stdout.strip() == "Hi", p.stdout)
    p = run("decode.py", "--morse", ".... . .-.. .-.. ---")
    check("decode morse", p.stdout.strip() == "HELLO", p.stdout)
    p = run("decode.py", "--morse", ".... . .-.. .-.. --- / .-- --- .-. .-.. -..")
    check("decode morse words", p.stdout.strip() == "HELLO WORLD", p.stdout)
    p = run("decode.py", "--morse", "--encode", "hello world")
    check("encode morse", p.stdout.strip() == ".... . .-.. .-.. --- / .-- --- .-. .-.. -..", p.stdout)
    p = run("decode.py", "--url", "flag%7Btest%7D")
    check("decode url", p.stdout.strip() == "flag{test}", p.stdout)
    p = run("decode.py", "--b32", base64.b32encode(b"flag{test}").decode())
    check("decode b32", p.stdout.strip() == "flag{test}", p.stdout)
    p = run("decode.py", "--hex", input_text="666c6167")
    check("decode stdin", p.stdout.strip() == "flag", p.stdout + p.stderr)
    inner = "flag{nested_chain}"
    hexed = base64.b64encode(inner.encode()).decode().encode().hex()
    p = run("decode.py", "--brute", hexed)
    check("brute chain", inner in p.stdout and "hex -> base64" in p.stdout, p.stdout + p.stderr)

    # ---------------- xor_tool.py ----------------
    p = run("xor_tool.py", "encrypt", "--key-hex", "42", "--text", "flag{single_xor}")
    hexlines = [l for l in p.stdout.splitlines() if l.startswith("hex:")]
    check("xor encrypt prints hex", bool(hexlines), p.stdout + p.stderr)
    ct_hex = hexlines[0].split()[1]
    check("xor encrypt value", bytes.fromhex(ct_hex) == bytes(b ^ 0x42 for b in b"flag{single_xor}"), ct_hex)
    p = run("xor_tool.py", "single", "--hex", ct_hex, "--top", "5")
    check("xor single finds key", "key=0x42" in p.stdout and "flag{single_xor}" in p.stdout, p.stdout + p.stderr)
    phrase = (b"The quick brown fox jumps over the lazy dog. This is a test of the repeating "
              b"key xor cracker with enough ciphertext to work reliably. flag{repeating_xor_ok}")
    outbin = TMP / "ct.bin"
    p = run("xor_tool.py", "encrypt", "--key", "secret", "--text", phrase.decode(), "--out", outbin)
    expected_ct = bytes(b ^ b"secret"[i % 6] for i, b in enumerate(phrase))
    check("xor encrypt file", outbin.exists() and outbin.read_bytes() == expected_ct, p.stdout + p.stderr)
    p = run("xor_tool.py", "encrypt", "--key", "secret", "-f", outbin)
    hx = [l for l in p.stdout.splitlines() if l.startswith("hex:")][0].split()[1]
    check("xor decrypt file", bytes.fromhex(hx) == phrase, p.stdout[:200] + p.stderr)
    p = run("xor_tool.py", "crack", "--file", outbin, "--max-keylen", "10")
    check("xor crack repeating key", "key='secret'" in p.stdout and "repeating_xor_ok" in p.stdout, p.stdout + p.stderr)

    # ---------------- rsa_tool.py ----------------
    p = run("rsa_tool.py", "decrypt", "--n", "3233", "--e", "17", "--p", "61", "--q", "53",
            "--c", str(pow(65, 17, 3233)))
    check("rsa decrypt p/q", "m (dec) = 65" in p.stdout, p.stdout + p.stderr)
    p = run("rsa_tool.py", "fermat", "--n", str(10007 * 10009))
    check("rsa fermat", "p = 10007" in p.stdout and "q = 10009" in p.stdout, p.stdout + p.stderr)
    p = run("rsa_tool.py", "wiener", "--n", "90581", "--e", "17993")
    order_ok = (("p = 239" in p.stdout and "q = 379" in p.stdout)
                or ("p = 379" in p.stdout and "q = 239" in p.stdout))
    check("rsa wiener", "d = 5" in p.stdout and order_ok, p.stdout + p.stderr)
    p = run("rsa_tool.py", "wiener", "--n", "90581", "--e", "17993", "--c", str(pow(65, 17993, 90581)))
    check("rsa wiener decrypt", "m (dec) = 65" in p.stdout, p.stdout + p.stderr)
    p = run("rsa_tool.py", "small-e", "--e", "3", "--c", str(65 ** 3), "--n", "1000000000000000003")
    check("rsa small-e", "m (dec) = 65" in p.stdout, p.stdout + p.stderr)
    m, n = 123456, 10 ** 12 + 39
    c, k = (m ** 3) % n, (m ** 3) // n
    p = run("rsa_tool.py", "small-e", "--e", "3", "--c", str(c), "--n", str(n), "--kmax", str(k + 10))
    check("rsa small-e with k", f"found with k = {k}" in p.stdout and f"m (dec) = {m}" in p.stdout,
          p.stdout + p.stderr)
    p = run("rsa_tool.py", "common-modulus", "--n1", "11413", "--e1", "7", "--e2", "11",
            "--c1", str(pow(42, 7, 11413)), "--c2", str(pow(42, 11, 11413)))
    check("rsa common-modulus", "m (dec) = 42" in p.stdout, p.stdout + p.stderr)
    from Crypto.PublicKey import RSA
    key = RSA.generate(1024)
    pem = TMP / "priv.pem"
    pem.write_bytes(key.export_key())
    p = run("rsa_tool.py", "info", "--pem", pem)
    check("rsa info pem", "bits = 1024" in p.stdout and f"n (dec) = {key.n}" in p.stdout
          and "key_type = private" in p.stdout, p.stdout[:300] + p.stderr)
    mm = 424242
    p = run("rsa_tool.py", "decrypt", "--pem", pem, "--c", str(pow(mm, key.e, key.n)))
    check("rsa decrypt pem", f"m (dec) = {mm}" in p.stdout, p.stdout[:300] + p.stderr)

    # ---------------- flagfinder.py ----------------
    ffdir = TMP / "ff"
    (ffdir / "sub").mkdir(parents=True)
    (ffdir / "a.txt").write_text("nothing here\nflag{plain_text_flag}\nmore\n")
    (ffdir / "sub" / "b.bin").write_bytes(b"\x00\x01\x02 binary junk flag{binary_string_flag} \x00\xff")
    (ffdir / "sub" / "c.txt").write_text("secret_12345 and shaastra{lower_case_ok}")
    p = run("flagfinder.py", ffdir)
    check("flagfinder text", "a.txt:2: flag{plain_text_flag}" in p.stdout, p.stdout + p.stderr)
    check("flagfinder binary strings", "b.bin@str+" in p.stdout and "flag{binary_string_flag}" in p.stdout,
          p.stdout + p.stderr)
    check("flagfinder exit 0", p.returncode == 0, str(p.returncode))
    p = run("flagfinder.py", ffdir / "a.txt", "--pattern", r"secret_[0-9]+")
    check("flagfinder custom pattern none", p.returncode == 1, p.stdout + p.stderr)
    p = run("flagfinder.py", ffdir / "sub" / "c.txt", "--pattern", r"secret_[0-9]+", "--case-sensitive")
    check("flagfinder custom pattern hit", "secret_12345" in p.stdout and p.returncode == 0,
          p.stdout + p.stderr)

    # ---------------- file_triage.py ----------------
    zpath = TMP / "sample.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as zf:
        zf.writestr("note.txt", "flag{in_zip}")
    p = run("file_triage.py", zpath, "--strings", "10")
    check("triage zip magic", "ZIP archive" in p.stdout, p.stdout[:300] + p.stderr)
    check("triage zip sha256", hashlib.sha256(zpath.read_bytes()).hexdigest() in p.stdout, p.stdout[:300])
    check("triage zip listing", "note.txt" in p.stdout and "zip entries (1)" in p.stdout, p.stdout[:600])
    check("triage zip strings", "flag{in_zip}" in p.stdout, p.stdout[:800])
    from PIL import Image
    png = TMP / "img.png"
    Image.new("RGB", (8, 8), (255, 0, 0)).save(png)
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_STORED) as zf:
        zf.writestr("hidden.txt", "flag{hidden_in_polyglot}")
    with open(png, "ab") as fh:
        fh.write(zbuf.getvalue())
    p = run("file_triage.py", png, "--strings", "10")
    check("triage png magic", "PNG image" in p.stdout, p.stdout[:300])
    check("triage embedded zip", "embedded:" in p.stdout and "ZIP@0x" in p.stdout, p.stdout[:600])
    check("triage polyglot flag in strings", "flag{hidden_in_polyglot}" in p.stdout, p.stdout[:1200])

    # ---------------- env_check.py ----------------
    p = run("env_check.py")
    check("env_check runs", p.returncode == 0 and "binaries available" in p.stdout
          and "python packages" in p.stdout, p.stdout[:200] + p.stderr)

    # ---------------- newchallenge.py ----------------
    wroot = TMP / "writeups"
    p = run("newchallenge.py", "misc", "Test Challenge!", "--root", wroot, "--points", "300")
    readme = wroot / "misc" / "test-challenge" / "README.md"
    check("newchallenge creates", readme.exists() and "# Test Challenge!" in readme.read_text()
          and "**Points:** 300" in readme.read_text(), p.stdout + p.stderr)
    p = run("newchallenge.py", "misc", "Test Challenge!", "--root", wroot)
    check("newchallenge refuses overwrite", p.returncode == 1, p.stdout + p.stderr)

    # ---------------- finalize.py dry run ----------------
    p = subprocess.run([sys.executable, str(SCRIPTS / "finalize.py")], capture_output=True, text=True,
                       cwd=str(REPO))
    check("finalize dry run", p.returncode == 0 and "DRY RUN" in p.stdout, p.stdout[:300] + p.stderr)

finally:
    shutil.rmtree(TMP, ignore_errors=True)

fails = [r for r in results if not r[1]]
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
sys.exit(1 if fails else 0)

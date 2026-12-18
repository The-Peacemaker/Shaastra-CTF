# Toolkit

Small, tested helpers written during the event. All scripts print `--help`.

| Script | Purpose |
| --- | --- |
| `env_check.py` | Verify which local tools and Python packages are available. |
| `newchallenge.py` | Scaffold `writeups/<category>/<slug>/` with a writeup template. |
| `decode.py` | Encode/decode base64, base32, hex, URL, ROT-N, Atbash, binary, Morse, plus auto-brute. |
| `xor_tool.py` | XOR encrypt/decrypt, single-byte brute force, repeating-key crack. |
| `rsa_tool.py` | RSA helpers: key info, decrypt with factors/key, Fermat, Wiener, small-e, common modulus. |
| `flagfinder.py` | Recursively search files/strings for flag-shaped tokens. |
| `file_triage.py` | Quick file identification: hashes, magic, entropy, embedded signatures, zip listing, strings. |
| `web_recon.py` | First-look web recon: headers, title, cookies, robots/sitemap, common file probe, optional save. |
| `finalize.py` | End-of-event: push, remove event marker, make repo public, print link. Dry-run by default. |
| `selftest.py` | Runs checks against every script above (45 checks, temp files only). |

## Notes

- `decode.py`, `xor_tool.py`, `flagfinder.py`, `file_triage.py`, `web_recon.py`, `env_check.py`, `newchallenge.py` are stdlib-only.
- `rsa_tool.py` needs `pycryptodome` only for PEM key files; integer-only subcommands are stdlib-only.
- On Windows use `python ...`; on Linux/macOS `python3 ...` if `python` is not aliased.

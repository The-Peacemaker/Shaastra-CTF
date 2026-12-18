#!/usr/bin/env python3
"""Build the combined Team Bit By Bit final writeup HTML + PDF."""
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
WRITEUPS = ROOT / "WRITEUPS"
OUT_HTML = ROOT / "final_writeup.html"
OUT_PDF = ROOT / "Bit_By_Bit_Shaastra_CTF_Final_Writeup.pdf"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

AI_BENEDICT = "https://share.gemini.google/Ta1QK7TcjX7C"
AI_GEORGE = "https://share.gemini.google/aC0XkgccLXxj"
GH_MAIN = "https://github.com/The-Peacemaker/Shaastra-CTF"
GH_GEORGE = "https://github.com/The-Peacemaker/Shaastra-CTF-George"
PDF_URL = GH_MAIN + "/blob/main/Bit_By_Bit_Shaastra_CTF_Final_Writeup.pdf"

MD_EXT = ["fenced_code", "tables", "sane_lists", "attr_list"]

def md_to_html(text: str) -> str:
    return markdown.markdown(text, extensions=MD_EXT, output_format="html5")

def read_file(name: str) -> str:
    return (WRITEUPS / name).read_text(encoding="utf-8", errors="replace")

def strip_first_h1(text: str) -> str:
    return re.sub(r"^\s*#\s+[^\n]*\n", "", text, count=1)

def extract_section(text: str, start_heading: str, end_markers: list[str]) -> str:
    start = text.find(start_heading)
    if start < 0:
        raise ValueError(f"start not found: {start_heading}")
    end = len(text)
    for m in end_markers:
        p = text.find(m, start + len(start_heading))
        if p >= 0:
            end = min(end, p)
    return text[start:end].strip()

def challenge_section(title: str, body_md: str, tag: str = "") -> str:
    body_md = strip_first_h1(body_md)
    body_html = md_to_html(body_md)
    tag_html = f'<span class="tag">{tag}</span>' if tag else ""
    return f'''
    <section class="challenge">
      <h2>{title} {tag_html}</h2>
      {body_html}
    </section>
    '''

def main() -> int:
    big = read_file("Shaastra_Writeup-1.md")
    # Split the 7-solves file into challenge sections.
    sec_judgment = extract_section(big, "# 1. osint / Judgment Day", ["\n---\n\n# 2. misc / Bananino"])
    sec_bananino = extract_section(big, "# 2. misc / Bananino", ["\n---\n\n# 3. pwn / ERROR 404!"])
    sec_error404 = extract_section(big, "# 3. pwn / ERROR 404!", ["\n---\n\n# 4. crypto / Quorum"])
    sec_quorum = extract_section(big, "# 4. crypto / Quorum", ["\n---\n\n# 5. crypto / Constant Time"])
    sec_constant = extract_section(big, "# 5. crypto / Constant Time", ["\n---\n\n# 6. misc / Torsion"])
    sec_torsion = extract_section(big, "# 6. misc / Torsion", ["\n---\n\n# 7. misc / Maze_puzzle"])
    sec_maze = extract_section(big, "# 7. misc / Maze_puzzle", ["\n---\n\n# Master screenshot checklist"])

    benedict_sections = [
        ("1. crypto / Time Capsule", read_file("Time_Capsule.md"), "crypto"),
        ("2. crypto / Quorum", sec_quorum, "crypto"),
        ("3. crypto / Constant Time", sec_constant, "crypto"),
        ("4. misc / Torsion", sec_torsion, "misc"),
        ("5. misc / Bananino", sec_bananino, "misc"),
        ("6. misc / Maze_puzzle", sec_maze, "misc"),
        ("7. pwn / ERROR 404!", sec_error404, "pwn"),
        ("8. pwn / DYnasty", read_file("DYnasty.md"), "pwn"),
        ("9. web / Laggy Tetris", read_file("Laggy_Tetris.md"), "web"),
    ]
    george_sections = [
        ("1. web / Php Login", read_file("Php_Login.md"), "web"),
        ("2. web / 404", read_file("404.md"), "web"),
        ("3. web / Aetherion Dynamics", read_file("Aetherion_Dynamics.md"), "web"),
        ("4. osint / Judgment Day", sec_judgment, "osint"),
        ("5. osint / Git World", read_file("Git_World.md"), "osint"),
        ("6. osint / Scan Mania", read_file("Scan_Mania.md"), "osint"),
        ("7. osint / Every Clue Counts", read_file("Every_Clue_Counts.md"), "osint"),
    ]

    flags = [
        ("crypto", "Time Capsule", "Shaastra{time.is.not.a.secret.key.2b9f}", "Benedict"),
        ("crypto", "Quorum", "Shaastra{never.zero.is.never.random.c58e}", "Benedict"),
        ("crypto", "Constant Time", "Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}", "Benedict"),
        ("misc", "Torsion", "Shaastra{s3lf_r3wr1t1ng_0pc0d3s}", "Benedict"),
        ("misc", "Bananino", "Shaastra{k3y_g3n_m4k3s_m3_d1zzy}", "Benedict"),
        ("misc", "Maze_puzzle", "Shaastra{y0u_3sc4p3d_th3_gl4d3_n0w_run_m4z3_runn3r}", "Benedict"),
        ("pwn", "ERROR 404!", "Shaastra{th3_c4k3_w4s_4_l13_but_th3_0v3rfl0w_w4s_r34l}", "Benedict"),
        ("pwn", "DYnasty", "Shaastra{th3_n0rth_r3m3mb3rs_3v3ry_r3turn_4ddr3ss}", "Benedict"),
        ("web", "Laggy Tetris", "Shaastra{n3v3r_g0nn4_g1v3_y0u_4n_I_p13c3}", "Benedict"),
        ("web", "Php Login", "Shaastra{w0w_u_g03_y03r_a45w3r}", "George"),
        ("web", "404", "Shaastra{th353_4r3_n0t_th3_p4g3s_y0u_4r3_l00k1ng_f0r}", "George"),
        ("web", "Aetherion Dynamics", "Shaastra{Wh1ch_D3v_L3ft_D3bug_M0d3_F1r3_H1m}", "George"),
        ("osint", "Judgment Day", "Shaastra{end.of.the.world.secret}", "George"),
        ("osint", "Git World", "Shaastra{m@ster_!n_g1t_commit}", "George"),
        ("osint", "Scan Mania", "Shaastra{Th!s_1s_the_fl@g}", "George"),
        ("osint", "Every Clue Counts", "Shaastra{900_NICOLLET_MALL}", "George"),
    ]
    flag_rows = "\n".join(
        f"<tr><td>{i}</td><td>{c}</td><td>{n}</td><td><code>{f}</code></td><td>{who}</td></tr>"
        for i, (c, n, f, who) in enumerate(flags, 1)
    )

    benedict_html = "\n".join(challenge_section(t, b, tag) for t, b, tag in benedict_sections)
    george_html = "\n".join(challenge_section(t, b, tag) for t, b, tag in george_sections)

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Bit By Bit — Shaastra CTF Prelims Round 2 — Final Writeup</title>
<style>
  @page {{ size: A4; margin: 17mm 15mm 17mm 15mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Segoe UI", Arial, sans-serif; color: #17202a; line-height: 1.48; font-size: 10.5pt; margin: 0; }}
  h1, h2, h3, h4 {{ font-family: "Segoe UI Semibold", "Segoe UI", Arial, sans-serif; color: #0b3d5c; line-height: 1.22; }}
  h1 {{ font-size: 25pt; margin: 0 0 8pt; }}
  h2 {{ font-size: 17pt; margin: 20pt 0 8pt; padding-bottom: 4pt; border-bottom: 2px solid #2f7da1; page-break-after: avoid; }}
  h3 {{ font-size: 13pt; margin: 14pt 0 5pt; page-break-after: avoid; }}
  h4 {{ font-size: 11pt; margin: 10pt 0 4pt; page-break-after: avoid; }}
  p {{ margin: 4pt 0; }}
  ul, ol {{ margin: 4pt 0 6pt 18pt; padding: 0; }}
  li {{ margin: 2pt 0; }}
  code {{ font-family: Consolas, "Courier New", monospace; background: #eef4f8; padding: 1px 4px; border-radius: 3px; font-size: 9.3pt; word-break: break-word; }}
  pre {{ background: #0f1c26; color: #e8f1f5; padding: 9pt 11pt; border-radius: 5px; overflow-x: hidden; white-space: pre-wrap; word-break: break-word; font-size: 8.7pt; line-height: 1.35; page-break-inside: avoid; }}
  pre code {{ background: transparent; color: inherit; padding: 0; font-size: 8.7pt; }}
  blockquote {{ margin: 7pt 0; padding: 6pt 10pt; border-left: 4px solid #2f7da1; background: #f3f8fb; color: #334; }}
  table {{ border-collapse: collapse; width: 100%; margin: 7pt 0 10pt; font-size: 9.2pt; }}
  th, td {{ border: 1px solid #b9ccd8; padding: 4pt 6pt; text-align: left; vertical-align: top; }}
  th {{ background: #e5f0f6; color: #0b3d5c; }}
  .cover {{ height: 247mm; display: flex; flex-direction: column; justify-content: center; text-align: center; page-break-after: always; }}
  .cover .kicker {{ letter-spacing: 2px; text-transform: uppercase; color: #2f7da1; font-weight: 700; font-size: 11pt; }}
  .cover .team {{ font-size: 36pt; font-weight: 800; color: #0b3d5c; margin: 8pt 0 2pt; }}
  .cover .sub {{ font-size: 15pt; color: #345; margin-bottom: 18pt; }}
  .cover .members {{ font-size: 15pt; font-weight: 600; margin: 6pt 0; }}
  .cover .result {{ display: inline-block; margin: 16pt auto; padding: 9pt 18pt; background: #0b3d5c; color: white; border-radius: 8px; font-size: 14pt; font-weight: 700; }}
  .cover .meta {{ color: #567; font-size: 10.5pt; margin-top: 8pt; }}
  .toc {{ background: #f3f8fb; border: 1px solid #c6dbe6; border-radius: 6px; padding: 10pt 16pt; }}
  .toc ol {{ columns: 2; column-gap: 28pt; }}
  .part {{ page-break-before: always; }}
  .part-banner {{ background: #0b3d5c; color: white; padding: 16pt 18pt; border-radius: 8px; margin-bottom: 12pt; }}
  .part-banner h1 {{ color: white; margin: 0; font-size: 22pt; }}
  .part-banner p {{ margin: 4pt 0 0; color: #d7ecf6; }}
  .challenge {{ margin-bottom: 8pt; }}
  .challenge h2 {{ page-break-before: auto; }}
  .tag {{ display: inline-block; font-size: 8pt; font-weight: 700; text-transform: uppercase; letter-spacing: 0.7px; background: #e1eff7; color: #0b5b7a; border: 1px solid #a9cfe0; border-radius: 10px; padding: 1px 7px; vertical-align: middle; }}
  .callout {{ background: #fff8e8; border: 1px solid #e9cf91; border-radius: 6px; padding: 8pt 11pt; margin: 8pt 0; }}
  .links a {{ color: #0b5b7a; text-decoration: none; word-break: break-all; }}
  .small {{ font-size: 9pt; color: #556; }}
  .avoid-break {{ page-break-inside: avoid; }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>

<div class="cover">
  <div class="kicker">Shaastra CTF · Prelims Round 2 · 18 December 2026</div>
  <div class="team">Bit By Bit</div>
  <div class="sub">Final Combined Writeup &amp; AI-Assisted Solve Log</div>
  <div class="members">Benedict Chacko Mathew &nbsp;·&nbsp; George Raju</div>
  <div class="result">16 / 16 challenges solved</div>
  <div class="meta">Crypto · Misc · Pwn · Web · OSINT</div>
  <div class="meta">This document contains both team members' separate first-person sections, the tools used, the reasoning behind each choice, the solve cycles, dead ends and defensive lessons.</div>
</div>

<h1>Team Overview</h1>
<p><strong>Team:</strong> Bit By Bit &nbsp;|&nbsp; <strong>Members:</strong> Benedict Chacko Mathew, George Raju<br>
<strong>Event:</strong> Shaastra CTF Prelims Round 2 — 18 December 2026<br>
<strong>Result:</strong> 16/16 challenges solved (crypto 3/3, misc 3/3, pwn 2/2, web 4/4, osint 4/4).</p>

<div class="toc">
<strong>Contents</strong>
<ol>
  <li>How we worked — the solve cycle</li>
  <li>Part 1 — Benedict Chacko Mathew (9 challenges)</li>
  <li>Part 2 — George Raju (7 challenges)</li>
  <li>All 16 flags</li>
  <li>Submission links (AI chats, GitHub, PDF)</li>
</ol>
</div>

<h2>How we worked — the solve cycle</h2>
<p>We treated every challenge as an evidence problem rather than a guessing game. The cycle we kept coming back to was:</p>
<ol>
  <li><strong>Understand the artifact</strong> — read the provided source, inspect file headers, map the protocol or API, and list what the challenge actually gives us.</li>
  <li><strong>Form one specific hypothesis</strong> — tie it to an observed input, file, field or state transition. We wrote down what result would disprove it.</li>
  <li><strong>Run a minimal probe</strong> — a single request, one local run, one file inspection. We avoided broad scanning and kept the challenge infrastructure clean.</li>
  <li><strong>Instrument or measure when black-box probing hides the state</strong> — for example, logging Befunge <code>g</code>/<code>p</code>/<code>~</code> events for Torsion, or solving the xorshift128+ state for Laggy Tetris.</li>
  <li><strong>Automate the recovery or search</strong> — small Python scripts for timestamp search, GF(256) linear algebra, GF(2) matrix inversion, BFS mapping and Tetris planning.</li>
  <li><strong>Verify locally and against the challenge service</strong> — a flag is only accepted after the unmodified local checker or the live service agrees.</li>
  <li><strong>Record the flag and the defensive lesson</strong> — every solve ends with what would have prevented it in a real system.</li>
</ol>

<table>
<tr><th>Tool / Technique</th><th>Used for</th><th>Why we chose it</th></tr>
<tr><td>Python 3 (stdlib)</td><td>All solvers, sockets, parsing, scripting</td><td>Fast to write, easy to verify, runs everywhere</td></tr>
<tr><td>WSL Ubuntu</td><td>Linux ELF binaries and debugfs</td><td>The challenge binaries are Linux x86-64; WSL gave us a native ELF environment on Windows</td></tr>
<tr><td><code>file</code>, <code>strings</code>, <code>readelf</code>, <code>nm</code>, <code>objdump</code></td><td>Bananino, ERROR 404!, DYnasty, disk triage</td><td>Quick static triage before deeper reversing or exploitation</td></tr>
<tr><td>PyCryptodome</td><td>Time Capsule, Quorum, Constant Time</td><td>AES-CBC/ECB/GCM and PKCS#7 padding without writing crypto primitives</td></tr>
<tr><td>z3 (BitVec)</td><td>Laggy Tetris RNG recovery</td><td>Bit-vector constraints express xorshift128+ cleanly and solve in ~2 seconds</td></tr>
<tr><td>TCP sockets / Python <code>socket</code></td><td>Maze_puzzle, DYnasty, ERROR 404!</td><td>Scripted exploration and reproducible challenge interaction</td></tr>
<tr><td>Git / GitHub CLI (<code>gh api</code>)</td><td>Git World, Judgment Day</td><td>Read-only history and PR inspection without touching real users</td></tr>
<tr><td><code>debugfs</code>, <code>pillow-heif</code>, base64</td><td>Scan Mania</td><td>Read-only ext4 extraction and HEIC/metadata inspection</td></tr>
<tr><td>Browser DevTools / <code>curl</code></td><td>Web challenges</td><td>See requests, headers and responses directly; reproduce with one command</td></tr>
</table>

<div class="part">
<div class="part-banner">
  <h1>Part 1 — Benedict Chacko Mathew</h1>
  <p>Crypto · Misc · Pwn · Web (Laggy Tetris) — 9 challenges</p>
</div>
<p>My half of the event focused on the crypto, misc, pwn and the Laggy Tetris challenge. I started with the source files and static inspection, then built small Python probes. When a challenge hid its state (Torsion's self-modifying Befunge program, Laggy Tetris's RNG, Maze_puzzle's live graph), I instrumented or automated the measurement rather than guessing. The sections below are written in first person and include the exact tools, reasoning, dead ends and lessons.</p>
{benedict_html}
</div>

<div class="part">
<div class="part-banner">
  <h1>Part 2 — George Raju</h1>
  <p>Web · OSINT — 7 challenges</p>
</div>
<p>My half focused on the web and OSINT challenges. For web challenges I read the client code and responses first, then tested the smallest hypothesis that could explain the behaviour. For OSINT I followed only the clues in the provided artifacts and the fictional accounts they linked to, keeping the investigation within the challenge scope. The sections below record the tools, reasoning, dead ends and defensive lessons in my own words.</p>
{george_html}
</div>

<div class="part">
<h1>All 16 Flags</h1>
<table>
<tr><th>#</th><th>Category</th><th>Challenge</th><th>Flag</th><th>Section</th></tr>
{flag_rows}
</table>

<h1>Submission Links</h1>
<div class="callout links">
<p><strong>Team:</strong> Bit By Bit — Benedict Chacko Mathew &amp; George Raju</p>
<p><strong>Benedict — AI chat:</strong> <a href="{AI_BENEDICT}">{AI_BENEDICT}</a></p>
<p><strong>George — AI chat:</strong> <a href="{AI_GEORGE}">{AI_GEORGE}</a></p>
<p><strong>Benedict — GitHub working directory:</strong> <a href="{GH_MAIN}">{GH_MAIN}</a></p>
<p><strong>George — GitHub working directory:</strong> <a href="{GH_GEORGE}">{GH_GEORGE}</a></p>
<p><strong>Final combined writeup (this PDF):</strong> <a href="{PDF_URL}">{PDF_URL}</a></p>
</div>

<h2>Repository contents</h2>
<ul>
  <li><code>Bit_By_Bit_Shaastra_CTF_Final_Writeup.pdf</code> — this combined writeup.</li>
  <li><code>WRITEUPS/</code> — individual Markdown writeups for every challenge.</li>
  <li><code>work/benedict/</code> — solve scripts, probes and notes for Benedict's challenges.</li>
  <li><code>work/george/</code> — solve scripts, probes and notes for George's challenges.</li>
  <li><code>scripts/</code> — toolkit and the PDF build script.</li>
  <li><code>challenge/</code> — the challenge files we were given.</li>
</ul>

<h2>AI-assisted workflow disclosure</h2>
<p>Both Gemini chats linked above start with the team disclosure (team name, both members, event). They document how we used an AI assistant as a technical writing and code-review copilot after and during the event: explaining the weaknesses, drafting writeup sections, and reviewing/structuring the solver logic. Every flag was obtained from the actual challenge infrastructure, and every script in the repository was run and verified locally or against the challenge service.</p>

<p class="small">Prepared for the Shaastra CTF Prelims Round 2 submission. All challenge targets were part of the authorized event; all OSINT personas were fictional and we did not contact any real person or service.</p>
</div>

</body>
</html>'''

    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({len(html):,} chars)")

    if not Path(CHROME).exists():
        print("Chrome not found; HTML only.", file=sys.stderr)
        return 1
    cmd = [
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        OUT_HTML.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        print(res.stdout, res.stderr, file=sys.stderr)
        return res.returncode
    print(f"Wrote {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

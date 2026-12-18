import pathlib, re, subprocess, sys
t = pathlib.Path(__file__).parents[4] / "WRITEUPS" / "Shaastra_Writeup-1.md"
text = t.read_text(encoding="utf-8")
print("title:", text.splitlines()[0])
flags = [
    "Shaastra{end.of.the.world.secret}",
    "Shaastra{k3y_g3n_m4k3s_m3_d1zzy}",
    "Shaastra{th3_c4k3_w4s_4_l13_but_th3_0v3rfl0w_w4s_r34l}",
    "Shaastra{never.zero.is.never.random.c58e}",
    "Shaastra{no.inverse.no.nonlinearity.no.secret.a6d3}",
    "Shaastra{s3lf_r3wr1t1ng_0pc0d3s}",
]
for f in flags:
    print(f, text.count(f))
# Extract Constant Time solver block and compare to tested file
blocks = re.findall(r"```python\n(.*?)\n```", text, re.S)
ct = [b for b in blocks if "distinct C_real values" in b]
print("ct blocks:", len(ct))
orig = (pathlib.Path(__file__).parent / "x" / "solve_constant_time.py").read_text(encoding="utf-8")
# writeup block is the trimmed version (docstring differs); just check key lines present
for needle in ["columns[p] = M(e_p)", "C_real", "solve_m(v_int ^ c_real)", "distinct C_real values from memo blocks:"]:
    print(needle, "in block:", needle in ct[0] if ct else False)
print("lines:", len(text.splitlines()), "bytes:", t.stat().st_size)

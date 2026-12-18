import pathlib, re
t = pathlib.Path(__file__).parents[4] / "WRITEUPS" / "Shaastra_Writeup-1.md"
text = t.read_text(encoding="utf-8")
blocks = re.findall(r"```python\n(.*?)\n```", text, re.S)
found = None
for b in blocks:
    if "candidates = [set(range(256))" in b:
        found = b
        break
print("found:", found is not None)
orig = (pathlib.Path(__file__).parent / "x" / "solve_quorum.py").read_text(encoding="utf-8")
print("identical_to_tested_solve:", found.strip() == orig.strip() if found else False)
out = pathlib.Path(__file__).parent / "x" / "_embedded_test.py"
out.write_text(found, encoding="utf-8")
print("wrote", out)

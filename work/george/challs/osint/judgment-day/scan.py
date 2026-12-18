import pathlib, re, subprocess
root=pathlib.Path(__file__).parent/"x"
pat=re.compile(rb"sealed:[0-9a-fA-F]{20,}|Shaastra\{[^}]+\}|TECHCOM_RELEASE_KEY\s*=\s*\S+|flag\{[^}]+\}", re.I)
longhex=re.compile(rb"[0-9a-f]{40,}", re.I)
for repo in sorted(root.iterdir()):
    if not repo.is_dir(): continue
    print(f"\n=== {repo.name} ===")
    objs=subprocess.run(["git","-C",str(repo),"cat-file","--batch-all-objects","--batch-check=%(objectname) %(objecttype) %(objectsize)"], capture_output=True, text=True).stdout.splitlines()
    print("objects", len(objs))
    for line in objs:
        parts=line.split()
        if len(parts)<3: continue
        oid, typ, size = parts[:3]
        if typ not in ("blob","commit","tag"): continue
        content=subprocess.run(["git","-C",str(repo),"cat-file","-p",oid], capture_output=True).stdout
        ms=list(pat.finditer(content))
        if ms:
            print(f"\n-- {typ} {oid} size={size} matches={len(ms)}")
            for mm in ms[:10]:
                s=max(0,mm.start()-120); e=min(len(content),mm.end()+120)
                print(content[s:e])
        # also long hex blobs that look like sealed payload without prefix?
        if typ=="blob":
            lh=longhex.findall(content)
            # filter git hashes in text? print if blob small and hex long unique
            for h in lh:
                if len(h)>=80:
                    print(f"  LONGHEX blob {oid} len={len(h)} {h[:120]}")

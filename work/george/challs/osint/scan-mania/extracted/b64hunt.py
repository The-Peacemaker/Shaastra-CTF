import base64, re
for path in [r'Pictures\flag', r'Pictures\window.png']:
    data=open(path,'rb').read()
    strs=re.findall(rb'[A-Za-z0-9+/=]{24,}', data)
    print(path, 'candidates', len(strs))
    seen=set()
    for s in strs:
        if s in seen: continue
        seen.add(s)
        cur=s
        for layer in range(10):
            # trim to multiple of 4
            t=cur.rstrip(b'=')
            # only try if looks base64-ish length>=20
            if len(t)<20: break
            pad=b'='*((4-len(t)%4)%4)
            try:
                d=base64.b64decode(t+pad, validate=False)
            except Exception:
                break
            if b'Shaastra' in d or (layer>0 and all(32<=c<127 for c in d)):
                print(' ', path, 'layer', layer, '->', d[:120])
                break
            cur=d

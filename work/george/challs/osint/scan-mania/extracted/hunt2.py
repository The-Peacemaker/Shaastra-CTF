import re
for path in [r'Pictures\flag', r'Pictures\window.png']:
    data=open(path,'rb').read()
    runs=re.findall(rb'[\x20-\x7e]{8,}', data)
    print(path, 'runs', len(runs))
    for r in runs:
        s=r.decode()
        if any(k in s for k in ['Vm','Vl','VT','VU','U2','Shaa','xmp','XMP','UserComment','XP','base64','flag','Flag']):
            print('  ', s[:200])

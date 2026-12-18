src=open('torsion.bf').read().split('\n')
for y in range(0,21):
    l=src[y] if y<len(src) else ''
    print(f'row {y:2d}:', ' '.join(f'{x}:{l[x]}' for x in range(min(len(l),80)) if l[x]!=' '))

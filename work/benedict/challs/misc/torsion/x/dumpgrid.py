src=open('torsion.bf').read()
lines=src.split('\n')
print('    '+''.join(str(i//10)+' ' if i%10==0 else ' ' for i in range(80)))
print('    '+''.join(str(i%10) for i in range(80)))
for y,l in enumerate(lines[:25]):
    print(f'{y:2d}: {l}')

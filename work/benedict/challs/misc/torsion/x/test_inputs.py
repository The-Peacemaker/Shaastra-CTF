import sys
from befunge import run
src=open('torsion.bf').read()
for inp in ['Shaastra{test}','A','Shaastra{'+'A'*10+'}']:
    try:
        print(repr(inp), '->', repr(run(src, inp, maxsteps=200000)))
    except Exception as e:
        print(repr(inp), 'ERR', e)

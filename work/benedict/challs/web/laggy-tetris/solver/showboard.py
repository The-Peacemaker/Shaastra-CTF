import json,sys
sys.path.insert(0,'solver')
from recover import recover
from planner import plan
data=json.load(open('start.json'))
seed,dt,r=recover(data['scores'],data['deal'],timeout_ms=60000)
wins,g,dt2=plan(seed,verbose=True)
h=__import__('engine').Game(seed)
for i,w in enumerate(wins):
    h.apply_window(w)
    print('--- after window',i+1,'lines',h.lines,'status',h.status,h.reason,'cur',h.cur)
    for row in h.rows(): print(row)

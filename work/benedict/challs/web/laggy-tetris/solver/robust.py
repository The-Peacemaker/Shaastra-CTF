import os,sys,time,multiprocessing as mp
sys.path.insert(0,'solver')
from planner import plan, replay_windows
def run(i):
    seed=os.urandom(16)
    t=time.time(); wins,g,dt=plan(seed); g2=replay_windows(seed,wins)
    return (i,seed.hex(),g.status,g.lines,len(wins),g.locked,g.garbage,round(dt,2),(g.status=='won' and g2.status=='won' and g2.lines>=50))
if __name__=='__main__':
    with mp.Pool(4) as p:
        for r in p.map(run, range(8)): print(r)

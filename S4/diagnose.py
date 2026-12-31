"""Identify the precise original stopping condition, without modifying the frozen executable."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'frozen'))
from independent_design import *
def diagnose(i):
    sp=register()[i]
    name=sp['family']+'_'+str(sp['replicate'])
    p,rules=independent(sp)
    for j in [7,8]:
        q=rules[j]
        try:
            run(p,q)
        except AssertionError as err:
            tb=err.__traceback__
            while tb.tb_next:tb=tb.tb_next
            v=tb.tb_frame.f_locals
            if 'sold' not in v or tb.tb_lineno!=415:raise
            t=v['d']
            for ix in np.where(v['sold']>q.initial_btc+1e-6)[0]:
                px=p['b'][t,ix]
                fill=v['flows']['sale'][t,ix]
                extra=v['sold'][ix]-q.initial_btc
                print(name,q.name,'market',ix,'day',mark_time(t),'BTC price',px,'BTC fill',fill,
                    'excess BTC',extra,'excess gross cents',extra*px*100)
        else:print(name,q.name,'inventory assertion passed')
if __name__=='__main__':
    verify_lock()
    for idx in sys.argv[1:]:diagnose(int(idx))

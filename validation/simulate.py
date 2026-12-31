"""Fresh matched-market study. Run with assertions enabled using Python 3.12."""
from pathlib import Path
import os, sys, json, hashlib, argparse, time, tempfile
from concurrent.futures import ProcessPoolExecutor
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'S4/boundary'))
import independent_design as model
import panel
CFG=json.loads((HERE/'design.json').read_text())
GRID=CFG['exercise_percent']
END=['pay','sale']
MODELS=['basic','uses','horizons']
FIELDS=['events','timely','alerts','false','renew','late','before_first','put_stops','put_hits','put_alerts','put_false','put_renew']
HORIZONS=json.loads((ROOT/'analysis/results/estimates.json').read_text())['horizons']
FIT=model.readfile(ROOT/'S4/boundary/results','models')
OP=model.readfile(ROOT/'S4/boundary/results','operating')
GROUPS=pd.read_csv(ROOT/'sensitivity/results/conditions.csv')
D=model.DATES
P=model.PUT

def verify():
    if not __debug__: raise RuntimeError('Run without -O.')
    model.verify_lock()
    for path,digest in {
       'analysis/results/estimates.json':'6c529a1633cbbaf293550c981b264f123cc00132db4223d00cd354a79e1ed928',
       'sensitivity/results/conditions.csv':'a487b4907751ecbea0610d484a8a1ccf493140b066051cd9e19850d4b7d62b0f',
       'validation/design.json':'15b2fad1ee747d88e8f198af0f161b689da2074445efc1dc7da2525963a07093',
       'validation/PROTOCOL.md':'7c2d10eedfe72fcc2ae2d4d1dd0cd106af5b304e09603bc2acc1600736bfe88f'}.items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
    prior=[s[k] for s in model.register() for k in ('seed','auxiliary_seed','bootstrap_seed')]+[31626041,31626042]
    new=[s[k] for s in registry() for k in ('seed','auxiliary_seed','bootstrap_seed')]
    assert not set(prior)&set(new) and len(set(new))==len(new)
    assert CFG['families']==model.FAMILIES
    assert model.RATIO==5 and model.CAP==3 and model.MINLEAD==7

def registry():
    return [dict(family=f,replicate=r,n=CFG['ordinary_size' if i==0 else 'challenge_size'],
                 seed=CFG['base_seed']+100*i+r,auxiliary_seed=CFG['aux_seed']+100*i+r,
                 bootstrap_seed=CFG['bootstrap_seed']+100*i+r)
            for i,f in enumerate(CFG['families']) for r in range(1,CFG['replications']+1)]

def pooled_projections(tape,history,lag,x):
    # Same alternative budget as Appendix C. Each worker owns its panel module.
    original=panel.cash_budget
    def project(d,r,cash,res,shares,first,pace,room):
        return original(d,r,cash+res,np.zeros_like(res),shares,first,pace,room)
    try:
        panel.cash_budget=project
        alt=panel.public_features(tape,history,lag)
    finally:
        panel.cash_budget=original
    assert np.allclose(alt['service_gap'],x['pooled_gap'],atol=1.e-5)
    extra={'hard_gap','gap50','gap0','gap180','gap365','gap_coins','first_due','need_per_session'}
    return {k:(alt if k in extra else x)[k] for k in HORIZONS['pay']['features']}

def score(tape,hist,lag):
    x=panel.public_features(tape,hist,lag)
    z=pooled_projections(tape,hist,lag,x)
    y=panel.outcomes(hist,lag)
    n=len(y['stop'])
    out=np.zeros((2,3,len(FIELDS),n),dtype='uint8')
    for e,ep in enumerate(END):
        obj=model.normalize(y,ep)
        for m,name in enumerate(MODELS):
            if name=='horizons':
                f=HORIZONS[ep]; cut=f['threshold']; info=z
            else:
                f=FIT[ep][name];cut=OP[ep]['thresholds'][name];info=x
            a,sel,leads,when=model.decisions(model.predict_linear(info,f)>=cut,obj)
            counts=[a[k] for k in FIELDS[:7]]
            if ep=='pay':
                # A review opened in the 90 days before the first put is charged
                # in that window. Hits come from the exact event date, not the month.
                day=np.r_[D,10**6][when]
                in_window=(day>=P-90)&(day<P)
                _,renewal=model.activate(sel)
                hits=(day+leads==P)&(leads>=7)
                counts[-1]=np.zeros(n,int)
                counts.extend([y['stop']==P,hits.sum(1),in_window.sum(1),
                         (in_window&(leads==0)).sum(1),(renewal&in_window).sum(1)])
            vv=np.stack(counts)
            assert vv.min()>=0 and vv.max()<256
            out[e,m,:len(vv)]=vv
            np.testing.assert_allclose(5*(vv[0]-vv[1])+vv[3]+.1*vv[2]+.15*vv[4],a['loss'],atol=1.e-8)
    return out

def force(tape,pct):
    t=tape['tenders'].copy()
    t[0,:]=pct/100.
    return dict(tape,tenders=t,actual=t[0])

def masks(tape):
    values=[]
    for ep in END:
        flag=np.ones(len(tape['ids']),bool)
        for r in GROUPS.loc[GROUPS.endpoint==ep].itertuples():
            x=tape['tenders'][0] if r.field=='tender1' else tape[r.field]
            if pd.notna(r.lower):flag &= x>=r.lower
            if pd.notna(r.upper):flag &= x<=r.upper
        values.append(flag)
    return np.stack(values)

def exercise(tape,policies,percent=None):
    base=tape if percent is None else force(tape,percent)
    lagset=CFG['reporting_delays'] if percent is None else [0]
    value=[]
    for policy in policies:
        h=model.run(base,policy)
        value.append(np.stack([score(base,h,lag) for lag in lagset]))
        del h
    return np.stack(value,axis=1)

def worker(task):
    spec,pct,dest=task
    stamp=time.monotonic()
    model.verify_lock()
    key=spec['family']+'_'+str(spec['replicate'])+('_draw' if pct is None else '_t'+str(pct))
    path=dest/(key+'.npz')
    tape,policies=model.independent(spec)
    data=exercise(tape,policies,pct)
    with path.open('xb') as fp:
        np.savez_compressed(fp,counts=data,original=(tape['tenders'][0]*100).astype(int),
           group=masks(tape),policies=np.array([p.name for p in policies]),fields=np.array(FIELDS))
    print('Completed',key,round(time.monotonic()-stamp,2),'seconds',flush=True)
    return key

def simulate(dest,workers):
    verify()
    dest.mkdir(parents=True,exist_ok=False)
    tasks=[(s,None,dest) for s in registry()]
    tasks += [(s,v,dest) for v in GRID for s in registry() if s['family']=='ordinary']
    with ProcessPoolExecutor(workers) as pool:
        for result in pool.map(worker,tasks):pass
    print('Complete',len(tasks),'jobs')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--workers',type=int,default=2)
    a=ap.parse_args()
    simulate(a.out,a.workers)

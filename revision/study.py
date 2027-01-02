"""Extension to the January 1 model. Run from a repository with S4/boundary intact."""
import os,sys,contextlib,time,json,hashlib,argparse
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[k]='1'
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'S4/boundary'))
import independent_design as m, engine, panel
import numpy as np, pandas as pd
from dataclasses import replace
from itertools import product
D=m.DATES
OLD=engine.A0
RR=engine.R
R0=panel.R0
CASH={'70':707000000.,'base':OLD,'95':959500000.}
TENDERS=(65,75,80,85,90,100)
BASE=[k for k in m.POOL if k!='pooled_gap']
SPLIT=['reported_cash','reported_reserve','floor','usable_excess']
EXTRA=['hard_gap','gap50','gap0','gap180','gap365','gap_coins','first_due','need_per_session']
FEATURES=dict(A=BASE,B=BASE+SPLIT,C=m.POOL+EXTRA,D=m.USE)
TARGETS={'pay':'ABCD','first':'CD','cross':'CD','volume':'CD'}
assert len(set(BASE))==len(BASE)
def check():
    assert __debug__
    m.verify_lock()
    assert hashlib.sha256((HERE/'PROTOCOL.md').read_bytes()).hexdigest()==(HERE/'PLAN.sha256').read_text().split()[0]
    assert OLD==847400000 and m.MINLEAD==7 and m.CAP==3
def inputs(f,r):
    i=m.FAMILIES.index(f)
    return dict(family=f,n=1000 if i==0 else 500,seed=272710000+100*i+r,auxiliary_seed=272720000+100*i+r,bootstrap_seed=272730000+100*i+r)
def allocate(key):
    # The move changes both balances already visible at opening and their bridged amounts.
    engine.A0=panel.A0=CASH[key]
    engine.R=panel.R=RR-(CASH[key]-OLD)
    panel.R0=R0-(CASH[key]-OLD)
    assert engine.R>engine.F0 and abs(engine.A0+engine.R-OLD-RR)<1e-4
def features(t,h,lag):
    # Compute both budgets within the same public report. Substitute no manager-only fields.
    original=panel.cash_budget
    alt=[]
    def two(d,r,cash,res,shares,first,pace,room):
        a=original(d,r,cash+res,np.zeros_like(res),shares,first,pace,room)
        b=original(d,r,cash,res,shares,first,pace,room)
        assert np.allclose(a['service_gap'],b['pooled_gap'],atol=1.e-5)
        a['gap_coins']=a['service_gap']
        alt.append(a)
        return b
    try:
        panel.cash_budget=two
        x=panel.public_features(t,h,lag)
    finally:panel.cash_budget=original
    coins=np.maximum(x['btc_disclosed'].astype(float),1e-8)
    # Use the original float64 price and holdings for the pooled projection.
    z=h['flow']['sale'].cumsum(axis=0)
    for j,d in enumerate(D):
        v=max(0,m.vintage(lag)[d][0])
        stock=h['q'].initial_btc-z[v]
        den=np.where(stock>0,stock,1e-8)
        alt[j]['gap_coins']=alt[j]['service_gap']*1e6/(t['b'][d]*.999*den)*100
    return {**{k:x[k] for k in m.USE},**{'pool_'+k:np.stack([a[k] for a in alt],axis=1).astype('float32') for k in EXTRA}}
def xset(x,name):
    return {k:x['pool_'+k] if name=='C' and k in EXTRA else x[k] for k in FEATURES[name]}
def data(t,h,lag):
    x=features(t,h,lag)
    y=panel.outcomes(h,lag)
    s=h['flow']['sale']
    f=np.argmax(s>0,axis=0)
    ix=np.arange(len(f))
    kind=(f>0).astype('int8')
    kind[h['flow']['restore_sale'][f,ix]>0]=2
    kind[h['flow']['buyback_sale'][f,ix]>0]=3
    rep=np.array([max(0,m.vintage(lag)[d][0]) for d in D])
    unreported=(f[:,None]==0)|(f[:,None]>rep)
    lead=f[:,None]-D
    a=np.where((lead>0)&(lead<=90),lead,0).astype('int16')
    assert np.all((a==0)|unreported)
    raw={k:y[k] for k in ('live','stop','pay','sale','episode_lead','first_lead')}
    raw.update(first_day=f,kind=kind,first_live=unreported&y['live'],first=a>=7,
       first_window=a,cross=y['episode_lead']>=7,episodes=(y['evt']>0).sum(1))
    return x,raw
def obj(y,ep):
    if ep=='pay':
        delta=y['stop'][:,None]-D
        el=np.where((delta>0)&(delta<=90),delta,0)
        events=(y['stop']>0).astype(int)
    elif ep=='first':
        el=y['first_window']; events=(y['first_day']>0).astype(int)
    else:
        el=y['episode_lead'];events=y['episodes']
    return dict(el=el,events=events,valid=y['first_live'] if ep=='first' else y['live'],
        first=y['first_lead'] if ep=='cross' else el,early=events*0,comp=np.zeros_like(el,bool),
        unsold=np.ones_like(el,'float32'))
def development(folder):
    check()
    folder.mkdir(exist_ok=False,parents=True)
    t=m.market(2000)
    split=m.parents()
    for q in m.branches():
        h=m.run(t,q)
        x,y=data(t,h,0)
        for s in ['fit','tune']:
            np.savez(folder/(s+'_'+q.name),**{k:v[split==s] for k,v in {**x,**y}.items()})
        del h,x,y
        print('prepared',q.name,flush=True)
def load(folder,subset):
    z={}
    for i,q in enumerate(m.branches()):
        with np.load(folder/(subset+'_'+q.name+'.npz')) as pack:
            for k in pack.files:
                v=pack[k];n=len(v)
                if not i:z[k]=np.empty((12*n,)+v.shape[1:],v.dtype)
                z[k][i*n:(i+1)*n]=v
    return z
def scorelist(models,x,short=False):
    scores={}
    for name,model in models.items():
        if short and name[:3]!='pay':continue
        scores[name]=m.predict_linear(xset(x,name[-1]),model)
    scores['faceD']=scores['payD']*(1+x['face90']/1000)
    scores['paceD']=scores['payD']*(1+x['need_per_session']/50)
    return scores
def tasks(short=False):
    pairs=[('pay',k) for k in ('payA','payB','payC','payD','faceD','paceD')]
    if not short:
        pairs.extend((ep,s+q) for ep in ('first','cross') for s in (ep,'volume') for q in 'CD')
    return pairs
def cuts(score,o):
    a=score[o['valid']]
    grid=np.unique(np.r_[np.arange(0,1.00001,.01),.001,.005,.995,.999])
    vals=np.unique(np.r_[-1.,np.quantile(a,grid,method='higher'),1.e22])
    rows=[]
    for cut in vals:
        out=m.decisions(score>=cut,o)[0]
        rows.append(dict(cut=float(cut),loss=out['loss'].mean(),opens=out['alerts'].mean()))
    return rows
def calibrate(rows,budget):
    # Two nearest distinct achieved review rates bracketing the target. Resolve ties by loss.
    low=min((r for r in rows if r['opens']<=budget),key=lambda v:(-v['opens'],v['loss'],-v['cut']))
    high=min((r for r in rows if r['opens']>=budget),key=lambda v:(v['opens'],v['loss'],-v['cut']))
    w=1. if low['opens']==high['opens'] else (high['opens']-budget)/(high['opens']-low['opens'])
    return [[low['cut'],w],[high['cut'],1-w]]
def fit(folder,dest):
    check()
    dest.mkdir(exist_ok=False,parents=True)
    z=load(folder,'fit')
    models={}
    for ep,names in TARGETS.items():
        for s in names:
            name=ep+s
            truth=z['sale' if ep=='volume' else ep]
            elig=z['first_live' if ep=='first' else 'live']
            models[name]=m.fit_linear(xset(z,s),truth,elig,FEATURES[s])
            print('trained',name,models[name]['iterations'],flush=True)
    del z
    a=load(folder,'tune')
    scores=scorelist(models,a)
    thresholds={};details=[]
    for ep,name in tasks():
        sc=scores[name];o=obj(a,ep);rows=cuts(sc,o)
        best=min((r for r in rows if r['opens']<=1.5),key=lambda v:(v['loss'],v['opens'],-v['cut']))
        methods={'free':[[best['cut'],1.]]}
        if ep=='pay':
            for b,k in [(0.75,'75'),(1.25,'125')]:
                methods[k]=calibrate(rows,b)
                if name=='payD':
                    w=min(b/best['opens'],1.)
                    methods['random'+k]=[[best['cut'],w],[1.e22,1.-w]]
        thresholds[ep+'_'+name]=methods
        details.extend(dict(task=ep,model=name,**r) for r in rows)
        print('tuned',ep,name,best,flush=True)
    pd.DataFrame(details).to_csv(dest/'calibration.csv',index=False)
    (dest/'fixed.json').write_text(json.dumps(dict(models=models,thresholds=thresholds),indent=1)+'\n')

# Compact case-level counts enable bootstrap reconstruction without saving daily market panels.
FIELDS=['events','timely','alerts','false','late','renew','hitput','put','lead','before']
def summarize(sc,cut,o,y,ep):
    v,sel,leads,when=m.decisions(sc>=cut,o)
    day=np.r_[D,1000000][when]
    hitput=((leads>=7)&(day+leads==m.PUT)).sum(axis=1) if ep=='pay' else v['alerts']*0
    assert np.all(v['alerts']==v['timely']+v['false']+v['late'])
    lead=np.where(leads>=7,leads,0).sum(axis=1)
    return np.stack([v[k] for k in FIELDS[:6]]+[hitput,y['stop']==m.PUT,lead,v['before_first']],1)
def score(x,y,trained,short):
    z=scorelist(trained['models'],x,short)
    results={}
    for ep,name in tasks(short):
        o=obj(y,ep)
        cuts=trained['thresholds'][ep+'_'+name]
        values={}
        for budget,mixture in cuts.items():
            if short and (budget!='free' or name not in ['payA','payB','payC','payD']):continue
            for cut,w in mixture:
                if w and cut not in values:values[cut]=summarize(z[name],cut,o,y,ep)
            results[ep+'_'+name+'_'+budget]=sum(w*values[t] for t,w in mixture if w)
    labels=np.stack([y[k] for k in ['first_day','kind','episodes','stop']],axis=1)
    return results,labels
def test(task):
    family,r,op,tender,experiment,folder,fixed=task
    path=folder/(f'{family}_{r}_{op}_{tender}_{experiment}.npz')
    if path.exists():return
    stamp=time.time()
    check()
    trained=json.loads(fixed.read_text())
    alloc=op!='base' or tender>0
    allocate(op)
    tape,policies=m.independent(inputs(family,r))
    if tender>0:
        tape['tenders'][0]=tender/100
        tape['actual']=tape['tenders'][0]
    if experiment=='wait':
        orig=next(q for q in policies if q.name=='wait20')
        policies=[replace(orig,wait=d,name='wait'+str(d)) for d in [0,5,10]]
    lags=[0,7,14] if family=='ordinary' and not alloc and experiment=='draw' else [0]
    rows=[];meta=[]
    for q in policies:
        h=m.run(tape,q)
        assert np.allclose((h['cum']['cash'][0]+h['cum']['res'][0])/100,RR+OLD)
        for lag in lags:
            x,y=data(tape,h,lag)
            assert np.allclose(x['reported_cash'][:,0],CASH[op]/1e6)
            res,lab=score(x,y,trained,alloc)
            rows.append(np.stack(list(res.values()),0))
            meta.append(lab)
            del res,x,y
        del h
    names=[ep+'_'+name+'_'+b for ep,name in tasks(alloc) for b in trained['thresholds'][ep+'_'+name] if not alloc or (b=='free' and name in ['payA','payB','payC','payD'])]
    out=np.stack(rows).reshape(len(policies),len(lags),len(names),-1,len(FIELDS))
    labs=np.stack(meta).reshape(len(policies),len(lags),-1,4)
    with path.with_suffix('.tmp').open('wb') as f:
        np.savez_compressed(f,counts=out,labels=labs,fields=FIELDS,names=names,policies=[q.name for q in policies],lags=lags)
    path.with_suffix('.tmp').rename(path)
    print('DONE',path.name,round(time.time()-stamp,1),flush=True)
def grid():
    for f in m.FAMILIES:
        for r in range(1,4):yield f,r,'base',0,'draw'
    for r in range(1,4):yield 'ordinary',r,'base',0,'wait'
    for o,t,r in product(CASH,TENDERS,range(1,4)):yield 'ordinary',r,o,t,'cash'
if __name__=='__main__':
    check()
    out=Path(sys.argv[1]);fixed=out/'fixed.json';assert fixed.is_file()
    folder=out/'blocks';folder.mkdir(exist_ok=True)
    with ProcessPoolExecutor(int(sys.argv[2])) as pool:
        for v in pool.map(test,[(f,r,o,t,e,folder,fixed) for f,r,o,t,e in grid()]):pass

"""Exploratory comparisons for the third draft. The original archive stays read-only.
Run from this directory with the extracted Strategy-Independent-Tests-v01 directory
as first argument and a NEW output directory as second argument."""
import os,sys,json,tempfile,gc
from pathlib import Path
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'
sys.dont_write_bytecode=True
archive=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
sys.path.insert(0,str(archive/'boundary'))
import numpy as np,pandas as pd
from independent_design import (register,independent,verify_lock,branches,market,parents,run,
     outcomes,replace,USE,POOL,fit_linear,predict_linear,candidates,choose,compact,normalize,
     decisions,readfile,DATES)
import panel
verify_lock()
fitted=readfile(archive/'boundary/results','models')
ops=readfile(archive/'boundary/results','operating')
# All distinct pooled predictors. The full 90-day service gap equals pooled_gap, already in POOL.
extra=['hard_gap','gap50','gap0','gap180','gap365','gap_coins','first_due','need_per_session']
names={'horizons':POOL+extra,'transferable':USE}
fields=extra+['service_gap']
endpoints=['pay','sale']
base_budget=panel.cash_budget

def alternative(mode):
    # Only the analyst's projections change. Keep dates, shares, coupons, trade limits
    # and cash outcomes fixed. Reserves below the floor supply no transferable excess.
    def project(d,r,cash,res,shares,first,pace,room):
        floor=panel.F0/1e6+(shares-panel.N0)*12/1e6-first*6.3125
        avail=np.maximum(res-floor,0.)
        pooled=cash+res if mode=='horizons' else cash+avail
        # Passing zero reserve suppresses a second credit for the amount already pooled.
        z=base_budget(d,r,pooled,np.zeros_like(res),shares,first,pace,room)
        return z
    return project

def features(p,v,mode,base):
    try:
        panel.cash_budget=alternative(mode)
        alt=panel.public_features(p,v)
    finally:
        panel.cash_budget=base_budget
    if mode=='horizons':
        assert np.allclose(alt['service_gap'],base['pooled_gap'],atol=1e-5)
    else:
        assert (alt['service_gap']<=base['service_gap']+1e-4).all()
    # Preserve the original observed accounts and pooled baseline. Replace projections only.
    return {k:(alt if k in fields else base)[k] for k in names[mode]}

def prepare(folder):
    sample=market(2000)
    for q in branches():
        print('Preparing',q.name,flush=True)
        v=run(sample,q)
        x=panel.public_features(sample,v)
        y=outcomes(v)
        arrays={k:y[k] for k in ['stop','live','pay','sale','evt','episode_lead','first_lead','unsold']}
        np.savez(folder/(q.name+'_labels.npz'),**arrays)
        for mode in names:
            z=features(sample,v,mode,x)
            np.savez(folder/(q.name+'_'+mode+'.npz'),**z)
            del z
        del x,y,v,arrays

def read_split(folder,which,split):
    rows=np.flatnonzero(parents()==split)
    out={}
    for j,q in enumerate(branches()):
        with np.load(folder/(q.name+'_'+which+'.npz')) as a:
            for k in a.files:
                t=a[k][rows]
                if k not in out:out[k]=np.empty((len(rows)*len(branches()),)+t.shape[1:],dtype=t.dtype)
                out[k][j*len(rows):(j+1)*len(rows)]=t
    return out

def train(folder):
    fits={};grid=[]
    y=read_split(folder,'labels','fit')
    yt=read_split(folder,'labels','tune')
    for k,cols in names.items():
        fits[k]={}
        x=read_split(folder,k,'fit')
        xt=read_split(folder,k,'tune')
        for end in endpoints:
            m=fit_linear(x,y[end],y['live'],cols)
            o=normalize(yt,end)
            z=predict_linear(xt,m)
            rows=[]
            for cut in candidates(k,z,yt['live']):
                st=decisions(z>=cut,o)[0]
                rows.append(dict(model=k,endpoint=end,threshold=cut,**compact(st)))
            grid.extend(rows)
            m['threshold']=float(choose(pd.DataFrame(rows)).threshold)
            fits[k][end]=m
            print('Fitted',k,end,m['threshold'],flush=True)
        del x,xt
        gc.collect()
    pd.DataFrame(grid).to_csv(dest/'selection.csv',index=False)
    (dest/'estimates.json').write_text(json.dumps(fits,indent=2,allow_nan=False)+'\n')
    return fits

def evaluate(spec,fits):
    p,rules=independent(spec)
    rep=spec['replicate']
    wait=next(q for q in rules if q.name=='wait20')
    rows=[]
    # Original 12 policies, then 3 alternatives changing only the waiting allowance.
    for q in rules+[replace(wait,name='wait'+str(w),wait=w) for w in (0,5,10)]:
        print('Scoring',rep,q.name,flush=True)
        v=run(p,q)
        y=outcomes(v)
        x=panel.public_features(p,v)
        for k in ['basic','uses']+(list(names) if q in rules else []):
            f=features(p,v,k,x) if k in names else x
            for end in endpoints:
                m=fits[k][end] if k in names else fitted[end][k]
                threshold=m['threshold'] if k in names else ops[end]['thresholds'][k]
                o=normalize(y,end)
                a,_,lead,dates=decisions(predict_linear(f,m)>=threshold,o)
                if end=='sale':
                    first=o['first'][np.arange(len(dates))[:,None],np.minimum(dates,len(DATES)-1)]
                    a['seven']=((first>=7)&(lead>=7)).sum(axis=1)
                    flag=o['truth'][np.arange(len(dates))[:,None],np.minimum(dates,len(DATES)-1)]
                    a['credited_without_forward']=((lead>=7)&~flag).sum(axis=1)
                    a['unmatched_with_forward']=((dates<len(DATES))&(lead==0)&flag).sum(axis=1)
                else:
                    a['before_first']=np.zeros(len(dates),int)
                rows.append(pd.DataFrame(dict(rep=rep,policy=q.name,market=p['ids'],model=k,endpoint=end,
                            **{b:a[b] for b in ['loss','events','alerts','false','late','renew','timely','missed','before_first','seven','credited_without_forward','unmatched_with_forward'] if b in a})))
            del f
        del v,x,y
    return pd.concat(rows,ignore_index=True).fillna(0)

def summarize(df):
    original=df[df.policy.isin([q.name for q in branches()])]
    ref=pd.read_csv(archive/'summary/policies.csv')
    ref=ref[(ref.family=='ordinary')&(ref.delay==0)&ref.model.isin(['basic','uses'])]
    key=['endpoint','model','policy']
    ck=original.groupby(key).agg({'events':'sum','alerts':'sum','timely':'sum','false':'sum','missed':'sum','before_first':'sum','loss':'mean'})
    ref=ref.set_index(key).fillna(0)
    assert len(ref)==48
    for col in ck:
        assert np.allclose(ck.loc[ref.index,col],ref[col],rtol=0,atol=1.e-7),col
    def group(data,keys):
        g=data.groupby(keys)
        tab=g[['events','alerts','false','late','renew','timely','missed','before_first','seven','credited_without_forward','unmatched_with_forward']].sum().astype(int)
        tab['cases']=g.size()
        tab['loss']=g.loss.mean()
        tab['coverage']=100*tab.timely/tab.events
        tab['precision']=100*tab.timely/tab.alerts
        return tab
    for name,data,key in [('budgets',original,['endpoint','model']),('waiting',df[df.policy.str.startswith('wait')&df.model.isin(['basic','uses'])],['endpoint','policy','model']),('policies',original,['endpoint','model','policy'])]:
        group(data,key).to_csv(dest/(name+'.csv'))
        group(data,['rep']+key).to_csv(dest/(name+'_by_replication.csv'))
    df.to_csv(dest/'paired_cases.csv.gz',index=False,compression=dict(method='gzip',mtime=0))
    print('All original counts and losses verified.',flush=True)

if __name__=='__main__':
    dest.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as folder:
        prepare(Path(folder))
        fits=train(Path(folder))
    summarize(pd.concat([evaluate(s,fits) for s in register() if s['family']=='ordinary'],ignore_index=True))
    verify_lock()

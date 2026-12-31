"""Compute matched losses, scenario checks and regret from independent simulation files."""
from simulate import CFG,GRID,FIELDS,MODELS,END,registry,verify
from pathlib import Path
import sys, json, hashlib
import numpy as np
import pandas as pd

def weight(n,seed):
    # The same weight matrix is used for all policy, rule, and tender variants in a market.
    b=CFG['draws']
    rows=np.random.default_rng(seed).integers(0,n,size=(b,n),dtype='int32')
    count=np.bincount((np.arange(b)[:,None]*n+rows).ravel(),minlength=n*b).reshape(b,n)
    return np.vstack([np.ones(n),count])/n

def interval(v,scale=1):
    # v is replication x (one point estimate + bootstrap draws).
    z=v.mean(axis=0)*scale
    return dict(mean=z[0],lo=np.quantile(z[1:],.025),hi=np.quantile(z[1:],.975),
                **{f'rep{i+1}':r*scale for i,r in enumerate(v[:,0])})

def unpack(arr):
    # arr is replication by policy by rule by metric by market.
    a=arr.mean(axis=1)
    t={k:a[:,:,i,:] for i,k in enumerate(FIELDS)}
    t['missed']=t['events']-t['timely']
    t['burden']=t['false']+.10*t['alerts']+.15*t['renew']
    t['put_burden']=t['put_false']+.10*t['put_alerts']+.15*t['put_renew']
    return t

def check(a):
    assert (a[:,:,:,0,:]==a[:,:,0:1,0,:]).all()
    assert (a[:,:,:,7,:]==a[:,:,0:1,7,:]).all()
    assert (a[:,:,:,1,:]<=a[:,:,:,0,:]).all()
    assert (a[:,:,:,6,:]<=a[:,:,:,1,:]).all()
    assert (a[:,:,:,2,:]<=3).all()
    assert (a[:,:,:,2,:]==a[:,:,:,1,:]+a[:,:,:,3,:]+a[:,:,:,5,:]).all()
    assert (a[:,:,:,8,:]<=a[:,:,:,7,:]).all()

def read(path,design):
    z=[np.load(path/(design+'_'+str(r)+'_draw.npz')) for r in (1,2,3)]
    assert all(v['fields'].tolist()==FIELDS and np.array_equal(v['policies'],z[0]['policies']) for v in z)
    split=np.stack([v['original'] for v in z])
    assert np.isin(split,[0,50,100]).all()
    groups=np.stack([v['group'] for v in z])
    a=np.stack([v['counts'] for v in z])
    names=z[0]['policies'].tolist()
    for v in z:v.close()
    return a,names,split,groups

def groupcheck(arr,mask,W,ep,where):
    v=unpack(arr)
    l=5*v['missed']+v['burden']
    d=l[:,1]-l[:,0]
    indicator=(d>1e-10).astype(float)
    y=mask.astype(float)
    assert (y.sum(axis=1)>0).all() and ((1-y).sum(axis=1)>0).all()
    def apply(m):
        return (W@m[...,None]).squeeze(-1)
    def calc(m):
        return apply(m*indicator)/apply(m)
    rates=calc(y),calc(1-y)
    rec=dict(objective=ep,condition=where,inside=int(mask.sum()),total=int(y.size),
             fraction_in=(indicator*y).sum()/y.sum(),fraction_out=(indicator*(1-y)).sum()/(1-y).sum(),
             gap_in=(d*y).sum()/y.sum(),gap_out=(d*(1-y)).sum()/(1-y).sum())
    # Conditional summaries pool market counts. Recompute each conditional ratio in every draw.
    def pooled(m):
        return apply(m*indicator).sum(0)/apply(m).sum(0)
    lo,hi=np.quantile((pooled(y)-pooled(1-y))[1:],[.025,.975])
    rec.update(rate_delta=rec['fraction_in']-rec['fraction_out'],lo=lo,hi=hi)
    for i,rr in enumerate((rates[0]-rates[1])[:,0]):rec[f'rep{i+1}']=rr
    return rec

def quantify(arr,W,info,summary,performance,regret,rep_cost=5):
    n=arr.shape[-1];policies=arr.shape[1]
    check(arr)
    t=unpack(arr)
    cost=rep_cost
    loss=cost*t['missed']+t['burden']
    never=cost*t['events'][:,0]
    put=cost*(t['put_stops']-t['put_hits'])+t['put_burden']
    # Bootstrapped market means. Share resamples for all alternatives.
    def avg(u):return W@u.transpose(0,2,1)
    def proj(u):return (W@u[...,None]).squeeze(-1)
    L=avg(loss);O=avg(t['alerts']);N=proj(never)
    def equal(i,j):
        target=np.minimum(O[:,:,i],O[:,:,j])
        def adjusted(k):
            share=target/np.maximum(O[:,:,k],1e-15)
            return N+(L[:,:,k]-N)*share
        return adjusted(i)-adjusted(j)
    D=loss[:,1]-loss[:,0]
    F=put[:,1]-put[:,0]
    DV=L[:,:,1]-L[:,:,0];EQ=equal(1,0)
    stats={'gap':DV,'equal_gap':EQ,'vs_projection':L[:,:,1]-L[:,:,2],
           'equal_vs_projection':equal(1,2),'vs_no_review':L[:,:,1]-N,
           'pooled_vs_no_review':L[:,:,0]-N}
    if info['endpoint']=='pay':
        stats.update(first=proj(F),later=proj(D-F),burden_gap=proj(t['burden'][:,1]-t['burden'][:,0]),
                     missed_gap=proj(t['missed'][:,1]-t['missed'][:,0]))
    else:
        stats['before_gain']=proj(t['before_first'][:,1]-t['before_first'][:,0])
    count=dict(cost=cost,markets=3*n,policies=policies)
    for k,v in stats.items():summary.append(dict(**info,**count,metric=k,**interval(v)))
    if cost==5:
        # Take minima within market after the policy averaging.
        oracle=loss[:,:2].min(axis=1)
        richer=np.minimum(loss.min(axis=1),never)
        for i,name in enumerate(MODELS+['none']):
            values=loss[:,i] if i<3 else never
            for choice,benchmark in [('two',oracle),('four',richer)]:
                if i>1 and choice=='two':continue
                r=values-benchmark
                r[np.abs(r)<1e-10]=0.
                assert r.min()>=0.
                regret.append(dict(**info,choice=choice,rule=name,mean_loss=values.mean(),
                     **interval(proj(r)),p95=np.quantile(r,.95),maximum=r.max(),
                     best_or_tied=int((r==0).sum()),markets=r.size))
        np.testing.assert_allclose((loss[:,1]-oracle)-(loss[:,0]-oracle),D,atol=1e-10)
        for j,name in enumerate(MODELS):
            counts={k:int(arr[:,:,j,i,:].sum()) for i,k in enumerate(FIELDS)}
            def pct(key,total):
                return 100*counts[key]/counts[total] if counts[total] else np.nan
            performance.append(dict(**info,rule=name,cases=policies*3*n,**counts,
                coverage=pct('timely','events'),precision=pct('timely','alerts'),
                before_pct=pct('before_first','events') if info['endpoint']=='sale' else np.nan,
                loss=loss[:,j].mean(),first_loss=put[:,j].mean(),later_loss=(loss[:,j]-put[:,j]).mean(),
                opens=t['alerts'][:,j].mean(),missed=t['missed'][:,j].mean(),review_cost=t['burden'][:,j].mean()))
    return DV,EQ,D

def run(path,out):
    verify()
    out.mkdir(parents=True,exist_ok=False)
    summary=[];performance=[];regret=[];vulnerable=[];primary=[];wins=[];stability=[]
    specs=registry()
    def test(title,v,direction):
        q=interval(v)
        ids=np.array(v[:,0])
        ok=(q['hi']<0 and ids.max()<0) if direction=='negative' else ((q['lo']>0 and ids.min()>0) if direction=='positive' else (q['lo']>=-.1 and q['hi']<=.1))
        primary.append(dict(test=title,criterion=direction,**q,passes=bool(ok)))
    for fam in CFG['families']:
        a,names,split,groups=read(path,fam)
        block=[b for b in specs if b['family']==fam]
        W=np.stack([weight(v['n'],v['bootstrap_seed']) for v in block])
        def batch(arr,ep,lag,selection,cost=5):
            info=dict(family=fam,delay=lag,endpoint=ep,scenario=selection)
            dv,eq,d=quantify(arr,W,info,summary,performance,regret,cost)
            if cost==5:
                wins.append(dict(**info,lower=int((d < -1e-10).sum()),equal=int((abs(d)<=1e-10).sum()),
                    higher=int((d>1e-10).sum()),markets=d.size))
            return dv,eq,d
        for ilag,lag in enumerate(CFG['reporting_delays']):
            for i,ep in enumerate(END):
                data=a[:,ilag,:,i]
                main=batch(data,ep,lag,'draw')
                for cost in [2,10]:batch(data,ep,lag,'draw',cost)
                if fam=='ordinary' and lag==0:
                    vulnerable.append(groupcheck(data,groups[:,i],W,ep,'original_group'))
                    vulnerable.append(groupcheck(data,split<100,W,ep,'below_full'))
                if 'wait20' in names:
                    less=data[:,[j for j,v in enumerate(names) if v!='wait20']]
                    skip=batch(less,ep,lag,'omit_wait20')
                    if fam=='ordinary' and ep=='sale' and lag==0:
                        for j,k in enumerate(['observed','equal']):
                            test('sale_all_'+k,main[j],'negative')
                            test('sale_without_wait20_'+k,skip[j],'positive')
        if fam=='ordinary':
            # Cross the same parent markets with eight first-exercise fractions.
            # Reconstruct the pre-existing random assignment as an internal check.
            mix=np.zeros_like(a[:,0])
            pairs={}; opened=None
            for p in GRID:
                z=np.stack([np.load(path/f'ordinary_{r}_t{p}.npz')['counts'][0] for r in (1,2,3)])
                if p in (0,50,100):mix+=z*(split==p)[:,None,None,None,None,:]
                # No review in the first-put window should change with the future tender.
                now=z[:,:,0,:,9,:]
                if opened is None:opened=now.copy()
                assert np.array_equal(now,opened),p
                for i,ep in enumerate(END):
                    result=batch(z[:,:,i],ep,0,'t'+str(p))
                    if ep=='pay':
                        pairs[p]=result
                        for cost in [2,10]:batch(z[:,:,i],ep,0,'t'+str(p),cost)
            np.testing.assert_array_equal(mix,a[:,0])
            for j,k in enumerate(['observed','equal']):
                small=.4*pairs[0][j]+.6*pairs[50][j]
                full=pairs[100][j]
                test('pay_full_'+k,full,'negative')
                test('pay_full_minus_lower_'+k,full-small,'negative')
                test('pay_lower_'+k,small,'within_0.10')
            for p in GRID:
                for q in [0,50,100]:
                    stability.append(dict(first=p,reference=q,**interval(pairs[p][0]-pairs[q][0])))
        print('Summarized',fam,flush=True)
    for key,rows in [('tests',primary),('comparisons',summary),('losses',performance),
                     ('regret',regret),('vulnerability',vulnerable),('ranking',wins),('exercise_differences',stability)]:
        pd.DataFrame(rows).to_csv(out/(key+'.csv'),float_format='%.10g',index=False)
    print(pd.DataFrame(primary).to_string(index=False))

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))

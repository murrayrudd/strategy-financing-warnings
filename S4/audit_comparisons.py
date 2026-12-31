"""Independent arithmetic checks, descriptive timing, matched share issuance and exclusions.
These diagnostics do not select new rules or replace the registered tests."""
import sys, json
import numpy as np,pandas as pd
from pathlib import Path
from reduce_results import home,reg,families,dates
def examine(folder,out):
    D=pd.read_csv(folder/'decisions.csv')
    G=[];E=[];W=[];S=[]
    for f in families:
        pools={}
        for spec in [s for s in reg if s['family']==f]:
            n=spec['n'];r=spec['replicate']
            stem=f+'_'+str(r)+'_'
            a=pd.read_csv(folder/(stem+'secondary_path_loss.csv.gz'))
            a=a[a.model.isin(['basic','uses'])]
            fin=pd.read_csv(folder/(stem+'financial.csv.gz'))
            last=fin[fin.day==722][['parent','branch','stop_day','stop_reason']]
            p=a[(a.endpoint=='pay')&(a.events==1)].merge(last,on=['parent','branch'])
            for (m,t),q in p.groupby(['model','stop_day']):
                S.append(dict(family=f,rep=r,model=m,day=t,date=(pd.Timestamp('2026-12-16')+pd.Timedelta(days=int(t))).date().isoformat(),
                       count=len(q),timely=q.timely.sum(),missed=q.missed.sum(),timely_30=q.lead30.sum()))
            if f!='contingent':
                for d in [273,639,722]:
                    at=fin[fin.day==d]
                    b=at[at.branch=='near'].set_index('parent')
                    for branch,g in at.groupby('branch'):
                        g=g.set_index('parent').reindex(b.index)
                        both=(b.stop_day==0)&(g.stop_day==0)
                        W.extend(dict(family=f,day=d,policy=branch,both=int(both[i]),
                            saved=int(b.stop_day[i]>0 and g.stop_day[i]==0),lost=int(b.stop_day[i]==0 and g.stop_day[i]>0),
                            extra_common=g.common_issued[i]-b.common_issued[i],extra_BTC=g.btc_sold[i]-b.btc_sold[i]) for i in b.index)
            # Bootstrap frequency weights independently of decision.py's index-based estimator.
            draws=np.random.default_rng(spec['bootstrap_seed']).integers(0,n,size=(2000,n),dtype='int32')
            B=np.stack([np.bincount(z,minlength=n) for z in draws]).astype(float)/n
            for lag,suf in dates.items():
                data=pd.read_csv(folder/(stem+suf+'parents.csv'))
                for e in ['pay','sale']:
                    A=[];base=None
                    for m in ['basic','uses']:
                        q=data[(data.endpoint==e)&(data.model==m)].sort_values('parent')
                        assert len(q)==n and list(q.parent)==list(range(n))
                        vals=q[['loss','alerts','events']].to_numpy()
                        if lag==0:
                            job=a[(a.endpoint==e)&(a.model==m)].groupby('parent')[['loss','alerts','events']].mean().sort_index()
                            assert abs(job.to_numpy()-vals).max()<1.e-6
                            vals=job.to_numpy()
                        g=np.vstack((vals.mean(axis=0),B@vals))
                        A.append(g)
                    target=np.minimum(A[0][:,1],A[1][:,1])
                    for g in A:
                        pkeep=target/np.maximum(1.e-15,g[:,1])
                        g[:,2]=pkeep*g[:,0]+(1-pkeep)*5*g[:,2]
                    diff=A[1]-A[0]
                    for col in [0,2]:
                        pools.setdefault((e,lag,col),[]).append(diff[:,col])
            if f!='contingent':
                for e in ['pay','sale']:
                    x=a[a.endpoint==e].pivot(index=['parent','branch'],columns='model',values='loss')
                    effects=(x.uses-x.basic).unstack('branch')
                    for pol in ['wait20','late','restore']:
                        v=effects.drop(columns=[pol]).mean(axis=1).to_numpy()
                        pools.setdefault((e,0,pol),[]).append(np.r_[np.mean(v),B@v])
        for (e,lag,col),values in pools.items():
            v=np.stack(values)
            agg=v.mean(axis=0)
            lo,hi=np.quantile(agg[1:],[.025,.975])
            if isinstance(col,str):
                E.append(dict(family=f,endpoint=e,omitted=col,difference=agg[0],low=lo,high=hi))
            else:
                sel=D[(D.family==f)&(D.endpoint==e)&(D.delay==('usual' if not lag else '_lag'+str(lag)))].iloc[0]
                expected=sel[['loss_delta','lo','hi']] if col==0 else sel[['equal_delta','equal_lo','equal_hi']]
                err=max(np.abs(expected.values.astype(float)-np.array([agg[0],lo,hi])))
                assert err<1e-6
                G.append(dict(family=f,endpoint=e,delay=lag,workload='actual' if col==0 else 'matched',
                        difference=agg[0],lo=lo,hi=hi,largest_error=err))
    pd.DataFrame(G).to_csv(out/'bootstrap_check.csv',index=False)
    pd.DataFrame(E).to_csv(out/'exclusion_intervals.csv',index=False)
    datesum=pd.DataFrame(S).groupby(['family','model','day','date'])[['count','timely','missed','timely_30']].sum().reset_index()
    datesum.to_csv(out/'timing_by_date.csv',index=False)
    rr=[]
    for (f,d,b),q in pd.DataFrame(W).groupby(['family','day','policy']):
        t=q[q.both==1]
        rr.append(dict(family=f,day=d,comparison_with_91d=b,paired=len(q),paid_both=len(t),
                    paid_only_comparison=q.saved.sum(),paid_only_91d=q.lost.sum(),
                    median_extra_common_if_both_paid=t.extra_common.median(),
                    median_extra_BTC_if_both_paid=t.extra_BTC.median()))
    pd.DataFrame(rr).to_csv(out/'matched_issuance.csv',index=False)
    print('Independent bootstrap comparisons',len(G),'maximum absolute discrepancy',max(x['largest_error'] for x in G))
if __name__=='__main__':
    examine(Path(sys.argv[1]) if len(sys.argv)>1 else home/'final/blocks',Path(sys.argv[2]) if len(sys.argv)>2 else home/'summary')

"""Read-only, paired decision rules for the next stage. This module never simulates a path."""
from independent_design import register,FAMILIES
from evaluate import boot_idx,table,np,pd,Path
def paired(frame,e,n,seed):
    a,b=(frame[(frame.endpoint==e)&(frame.model==k)].set_index('parent').sort_index() for k in ['basic','uses'])
    assert a.index.equals(b.index) and a.index.is_unique and len(a)==n
    np.testing.assert_allclose(a.events,b.events)
    idx=boot_idx(n,seed)
    def values(x):
        mean=lambda v:np.r_[v.mean(),v.to_numpy()[idx].mean(axis=1)]
        return mean(x.loss),mean(x.alerts),mean(5*x.events)
    u,v,w=values(a);s,t,r=values(b)
    z=np.minimum(v,t)
    equal=(r+(s-r)*z/np.maximum(1e-15,t))-(w+(u-w)*z/np.maximum(1e-15,v))
    supported=min((a.events>0).sum(),(a.alerts>0).sum(),(b.alerts>0).sum())>=100
    return np.stack([s-u,equal]),supported,max(v[0],t[0])
def assess(folder):
    """Summarize a complete set of independent blocks. No exclusions or retuning."""
    folder=Path(folder)
    out=[]
    for family in FAMILIES:
        specs=[v for v in register() if v['family']==family]
        for delay in ['','_lag7','_lag14']:
            for e in ['pay','sale']:
                paired_rows=[];support=[];load=[];omissions=[];versus_naive=[]
                for v in specs:
                    name=family+'_'+str(v['replicate'])+delay
                    f=pd.read_csv(folder/(name+'_parents.csv'))
                    values,ok,h=paired(f,e,v['n'],v['bootstrap_seed'])
                    if not delay:
                        r=pd.read_csv(folder/(name+'_secondary_performance.csv'))
                        q=r[r.endpoint==e].set_index('model').loss_per_path
                        versus_naive.append(q['uses']-q[['none','always','all']].min())
                    paired_rows.append(values);support.append(ok);load.append(h)
                    if family!='contingent':
                        d=pd.read_csv(folder/(name+'_drop.csv'))
                        assert (d.endpoint==e).sum()==12
                        omissions.append(d.loc[d.endpoint==e,'delta'].max())
                estimates=np.stack(paired_rows)
                pooled=estimates.mean(axis=0)
                intervals=np.quantile(pooled[:,1:],[.025,.975],axis=1)
                worst=estimates[:,:,0].max(axis=0)
                won=bool((worst<0).all() and (intervals[1]<0).all())
                status='insufficient' if not all(support) else 'pass' if won else 'fail'
                out.append(dict(family=family,delay=delay or 'usual',endpoint=e,
                    loss_delta=pooled[0,0],lo=intervals[0,0],hi=intervals[1,0],
                    equal_delta=pooled[1,0],equal_lo=intervals[0,1],equal_hi=intervals[1,1],
                    worst_rep=worst[0],worst_equal=worst[1],status=status,
                    max_workload=max(load),within_tuning_budget=max(load)<=1.5+1e-8,
                    worst_against_naive=max(versus_naive,default=np.nan),
                    max_drop_delta=max(omissions,default=np.nan),
                    no_drop_reversal=all(x<0 for x in omissions) if omissions else None))
    return pd.DataFrame(out)
if __name__=='__main__':
    import sys
    target=Path(sys.argv[1])
    table(target/'decisions.csv',assess(target))

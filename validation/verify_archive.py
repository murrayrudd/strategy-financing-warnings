"""Check the new calculation against the original independent ordinary markets."""
from simulate import *
def audit():
    verify()
    table=pd.read_csv(ROOT/'analysis/results/budgets_by_replication.csv')
    timing=pd.read_csv(ROOT/'S4/summary/payment_timing_replicates.csv')
    for spec in model.register()[:3]:
        tape,policies=model.independent(spec)
        r=spec['replicate']
        counts=np.stack([score(tape,model.run(tape,q),0) for q in policies])
        totals=counts.sum(axis=(0,-1))
        for i,ep in enumerate(END):
            for j,m in enumerate(MODELS):
                v=dict(zip(FIELDS,totals[i,j].astype(int)))
                row=table[(table.rep==r)&(table.endpoint==ep)&(table.model==m)].iloc[0]
                for k in FIELDS[:7]:assert v[k]==row[k],(r,m,ep,k,v[k],row[k])
                loss=5*(v['events']-v['timely'])+v['false']+.10*v['alerts']+.15*v['renew']
                assert abs(loss/row.cases-row.loss)<1e-8
                if ep=='pay' and j<2:
                    f=timing[(timing.rep==r)&(timing.model==m)&(timing.family=='ordinary')].iloc[0]
                    assert (v['put_stops'],v['put_hits'],v['put_alerts'],v['put_false'])==(f.events_first,f.hits_first,f.alerts_first,f.false_first)
                    assert v['put_renew']==0
        print('Matched all archived payment and sales totals and first-put counts for replication',r,flush=True)
if __name__=='__main__':audit()

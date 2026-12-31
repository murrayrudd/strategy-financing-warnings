"""Post-test description of payment timing. No new fit, thresholds or paths.
Remove the accounting contribution of the first deadline without allocating vacant
review slots. Bound the unobserved calendar allocation of renewal charges."""
from pathlib import Path
import pandas as pd,numpy as np
from reduce_results import home,reg,families
import sys
def measure(folder,out):
    result=[];timing=[]
    for f in families:
        for r in (1,2,3):
            stem=f+'_'+str(r)
            def read(what):
                return pd.read_csv(folder/(stem+'_'+what+'.csv.gz'))
            a=read('secondary_openings')
            a=a[(a.endpoint=='pay')&a.model.isin(['basic','uses'])]
            z=read('secondary_path_loss')
            z=z[(z.endpoint=='pay')&z.model.isin(['basic','uses'])]
            t=read('financial')
            t=t[t.day==722][['parent','branch','stop_day']]
            ind=['branch','parent']
            for m in ['basic','uses']:
                g=z[z.model==m].merge(t,on=ind,validate='one_to_one')
                b=a[a.model==m]
                last=b[b.order==3][ind+['review_day']]
                g=g.merge(last,on=ind,how='left',validate='one_to_one')
                for day,v in g[g.stop_day>0].groupby('stop_day'):
                    capped=(v.review_day<day-90)
                    assert not (v.timely.gt(0)&capped).any()
                    timing.append(dict(family=f,rep=r,model=m,day=day,events=len(v),caught=v.timely.sum(),misses=v.missed.sum(),
                         cap_filled_before_window=capped.sum(),late=(v.lead1-v.timely).sum()))
                first=g.stop_day==273
                a1=b[b.review_day.between(183,272)]
                assert a1.timely.sum()==g[first].timely.sum()
                assert (a1.episode_lead.eq(0)|((a1.review_day+a1.episode_lead)==273)).all()
                cost_ex_renew=5*g[first].missed.sum()+.1*len(a1)+a1.episode_lead.eq(0).sum()
                full=g.loss.sum()
                # At most one renewal per opening of order 2 or 3. Allocate all feasible
                # renewal surcharges to this deadline for one bound, and none for the other.
                extra=.15*min((a1.order>1).sum(),g.renew.sum())
                result.append(dict(family=f,rep=r,model=m,paths=len(g),events=g.events.sum(),events_first=first.sum(),
                    hits_first=g[first].timely.sum(),hits_other=g[~first].timely.sum(),alerts_first=len(a1),
                    false_first=a1.episode_lead.eq(0).sum(),first_renewal_max=extra,
                    full_loss=full,first_min=cost_ex_renew,first_max=cost_ex_renew+extra,
                    rest_min=full-cost_ex_renew-extra,rest_max=full-cost_ex_renew))
    p=pd.DataFrame(result)
    p.to_csv(out/'payment_timing_replicates.csv',index=False)
    q=p.groupby(['family','model']).sum(numeric_only=True)
    rows=[]
    for f in families:
        b=q.loc[f,'basic'];d=q.loc[f,'uses']
        n=b.paths
        rows.append(dict(family=f,cases=n,first=b.events_first,other=b.events-b.events_first,pooled_first=b.hits_first,dated_first=d.hits_first,
                     pooled_other=b.hits_other,dated_other=d.hits_other,other_min_delta=(d.rest_min-b.rest_max)/n,
                     other_max_delta=(d.rest_max-b.rest_min)/n,first_min_delta=(d.first_min-b.first_max)/n,
                     first_max_delta=(d.first_max-b.first_min)/n))
    pd.DataFrame(rows).to_csv(out/'first_deadline.csv',index=False)
    pd.DataFrame(timing).groupby(['family','day','model'])[['events','caught','misses','cap_filled_before_window','late']].sum().reset_index().to_csv(out/'budget_by_date.csv',index=False)
if __name__=='__main__':
    measure(Path(sys.argv[1]) if len(sys.argv)>1 else home/'final/blocks',Path(sys.argv[2]) if len(sys.argv)>2 else home/'summary')

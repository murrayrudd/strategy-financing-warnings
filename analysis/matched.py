"""Paired payment leads, classification check, and allocation of review costs.
Use the original independent test archive as input. No re-estimation."""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
a=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
matched=[]
for r in (1,2,3):
    z=pd.read_csv(a/f'final/blocks/ordinary_{r}_secondary_openings.csv.gz')
    z=z[z.model.isin(['basic','uses'])]
    z=z[(z.endpoint=='pay')&z.timely].copy()
    z['rep']=r
    z['day']=z.review_day+z.episode_lead
    matched.append(z.pivot(index=['rep','branch','parent','day'],columns='model',values='episode_lead'))
f=pd.concat(matched)
assert (f.count().values==[13005,17779]).all()
f['difference']=f.uses-f.basic
f.to_csv(out/'payment_leads.csv.gz',compression=dict(method='gzip',mtime=0))
summary=[]
for dt,g in [('all',f),*f.groupby('day')]:
    h=g.dropna()
    summary.append(dict(day=dt,pooled_only=g.uses.isna().sum(),dated_only=g.basic.isna().sum(),
                  both=len(h),dated_earlier=(h.difference>0).sum(),same=(h.difference==0).sum(),
                  pooled_earlier=(h.difference<0).sum(),median_difference=h.difference.median(),
                  mean_difference=h.difference.mean()))
pd.DataFrame(summary).to_csv(out/'lead_comparison.csv',index=False)
q=pd.read_csv(a/'summary/payment_timing_replicates.csv')
p=q[q.family=='ordinary'].groupby('model').sum(numeric_only=True)
assert (p.first_min==p.first_max).all()
p['first_late']=p.alerts_first-p.false_first-p.hits_first
p['loss_in_first_window']=5*(p.events_first-p.hits_first)+p.false_first+.1*p.alerts_first
assert np.allclose(p.first_min,p.loss_in_first_window)
p['other_loss']=p.full_loss-p.loss_in_first_window
p=p[['paths','events','events_first','hits_first','hits_other','alerts_first','false_first','first_late','loss_in_first_window','other_loss','full_loss']]
p.loc['pooled_minus_dated']=p.loc['basic']-p.loc['uses']
p.to_csv(out/'payment_costs.csv')
print(pd.DataFrame(summary).to_string(index=False),p.to_string(),sep='\n')

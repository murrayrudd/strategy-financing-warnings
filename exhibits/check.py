from tables import *
import itertools,re,hashlib
from pathlib import Path
def close(x,y,tol=1e-6):assert abs(x-y)<tol,(x,y)
def run():
 # table sources and accounting
 w=pd.read_csv(base/'S1/data/weekly.csv')
 for k,v in [('mstr_net_m',1635.3),('mstr_shares',17775453),('mstr_btc_m',339.8),('mstr_buybacks_m',1141.5),('mstr_cash_m',153.9)]:
  close(w[k].sum(),v)
 l=pd.read_csv(base/'S1/results/ledger.csv');cut=l[l.at_et<='2026-12-16T16:00:00']
 close(cut.end_reserve_usd.iloc[-1],3659647870.73)
 close(ac.annual_usd.sum(),1299682340.25)
 close(1010-w.iloc[-1].cash_end_m,162.6)
 close(100*w.iloc[-1].cash_end_m/1010,83.9,.05)
 close((w.iloc[6].cash_end_m+w.iloc[6].reserve_end_m)-(w.iloc[7].cash_end_m+w.iloc[7].reserve_end_m),81.2)
 assert t.principal_usd.sum()==6713659000
 assert fin.stops.sum()==20067
 assert list(fin.loc[['last_day','late_receipt','wait20','year'],'stops'])==[321,2307,0,945]
 payments=data('timing_by_date',family='ordinary')
 assert payments[payments.model=='uses']['count'].sum()==20067
 assert payments[payments.model=='uses']['timely'].sum()==17779
 p=ord0('performance')
 for x in p.itertuples():
  assert x.alerts==x.timely+x.false+x.late
  assert x.events==x.missed+x.timely
  close((x.false+x.renew*.15+.10*x.alerts+5*x.missed)/x.paths,x.loss)
 for r in dg.itertuples():
  close(r.loss_delta,r.B_loss-r.A_loss)
  assert (r.status=='pass')==(max(r.hi,r.equal_hi,r.worst_rep,r.worst_equal)<0)
 assert (dg.status=='pass').sum()==32
 assert (dg.query('endpoint=="pay"').status=='pass').sum()==14
 assert len(dg)==36
 for e,adv in [('pay',33.6),('sale',13.4)]:
  a,b=[op.loc[(e,m)] for m in ['basic','uses']];close((1-b.loss/a.loss)*100,adv,.05)
  row=dg[(dg.endpoint==e)&(dg.family=='ordinary')&(dg.delay==0)].iloc[0]
  close(row.loss_delta,b.loss-a.loss)
  separate=[]
  for runid in range(1,4):
   z=pd.read_csv(base/f'S4/final/blocks/ordinary_{runid}_parents.csv')
   c=z[z.endpoint==e].groupby('model')[['alerts','events','loss']].mean()
   q=c.loc[['basic','uses']];take=q.alerts.min()/q.alerts
   cost=q.loss*take+5*q.events*(1-take)
   separate.append(cost.loc['uses']-cost.loc['basic'])
  close(row.equal_delta,np.mean(separate))
  close(b.events,20067 if e=='pay' else 16887)
  close(b.timely-a.timely,4774 if e=='pay' else 2513)
  close(b.breakeven_vs_none,1.84 if e=='pay' else 2.99,.0051)
 g=ord0('policies',endpoint='sale',model='uses').set_index('policy')
 assert (g.timely.sum(),g.before_first.sum(),g.events.sum())==(12038,3888,16887)
 assert g.at['retire','before_first']==0 and g.at['retire','events']==2959
 assert g.at['wait20','before_first']==2103
 assert 12038-3888==8150
 basic=ord0('policies',endpoint='sale',model='basic').set_index('policy')
 inc=(g.timely-basic.timely)
 assert inc.wait20==2201 and inc.drop('wait20').sum()==312
 z=(g.loss-basic.loss);w=z.drop('wait20').mean()
 close(w,.111,.00051)
 close(100*w/(w-z.wait20),2.5,.05)
 pair=data('first_put_pairs',family='ordinary',model='uses').iloc[0]
 assert (pair.additional_stops,pair.additional_stops_below_8535,pair.matched_alerts,pair.identified_difference_cases)==(442,365,887,403)
 sc=data('secondary_contrasts',endpoint='pay',contrast=['access_to_tag','access_to_mandate'])
 assert (sc.preferred_replicates==3).all() and len(sc)==12
 assert data('exclusion_intervals',endpoint='sale',omitted='wait20').low.min()>0
 assert (data('omissions',endpoint='sale',delay=0,omit='wait20').reversals==3).all()
 for i,tab in holder.items():
  assert len(tab['heads'])==len(tab['width'])
 print('Passed the opening reconciliation, underlying event counts, review costs, alternative workloads, policy exclusions, matched settlements, disclosures and all 36 comparison outcomes.')
if __name__=='__main__':
 run()


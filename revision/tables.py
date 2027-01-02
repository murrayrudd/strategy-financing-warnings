"""Rebuild tables for the additional analysis and check the numerical claims in the text.
Run from the repository root with Python 3.12. Do not disable assertions.
"""
import numpy as np
import pandas as pd
import sys
from pathlib import Path
assert __debug__
src,dest=map(Path,sys.argv[1:3]);dest.mkdir(exist_ok=True,parents=True)
def load(x):
    return pd.read_csv(src/(x+'.csv'))
def ordinary(df):
    return df.query('family=="ordinary" and sample=="draw" and delay==0')
def save(df,k):
    df.to_csv(dest/('Table-'+k+'.csv'),index=False,float_format='%.11g')
m=ordinary(load('performance'))
ci=ordinary(load('comparisons')).query('cost==5')
def at(task,model,cap='free'):
    z=m[(m.endpoint==task)&(m.model==model)&(m.budget==cap)]
    assert len(z)==1
    return z.iloc[0]
assert len(list((src/'blocks').glob('*.npz')))==75
for rep in [1,2,3]:
    with np.load(src/'blocks'/f'ordinary_{rep}_base_0_draw.npz') as z:
        assert list(z['lags'])==[0,7,14]
        assert z['counts'].shape==(12,3,28,1000,10)
        assert (z['labels'][list(z['policies']).index('restore'),0,:,0]==1).all()
        assert (z['labels'][list(z['policies']).index('retire'),0,:,0]==2).all()
        for i,name in enumerate(z['names']):
            task,model,cap=name.split('_')
            row=at(task,model,cap)
            assert row.cases==36000
            x=z['counts'][:,0,i,:,:]
            assert np.allclose(x[...,2],x[...,1]+x[...,3]+x[...,4])
            assert np.all(x[...,2]<=3.000001)
            if rep==1 and i==0: counts=np.zeros((len(z['names']),6))
            counts[i]+=x[...,:6].sum((0,1))
            if rep==3:
                want=np.array([row[j] for j in ['events','hits','openings','unmatched','late','renewals']])
                assert np.allclose(counts[i],want,rtol=1.e-8)
                e,h,o,u,l,n=want
                assert abs((5*(e-h)+u+.1*o+.15*n)/36000-row.loss)<1e-7
a=pd.read_csv(src/'exposure.csv.gz').query('day==273').set_index(['policy','rep','market']).sort_index()
near=a.loc['near'];release=a.loc['release'];sale=a.loc['last_day']
assert (near.issued==release.issued).all() and (near.issued==sale.issued).all()
match=load('reserve_or_sale').set_index(['rep','market']).sort_index()
mask=near.stop>0
assert (mask==(sale.btc_sold>0)).all() and (mask==(match.sale>0)).all()
assert np.allclose(near.principal_paid+match.transfer,release.principal_paid)
assert np.allclose(release.principal_paid,sale.principal_paid)
assert (release.principal_paid[mask]==1010000000).all()
assert (sale.stop==0).all() and (release.stop==0).all()
assert (match[mask].sale<8535).sum()==318 and len(match[mask])==390
assert match[mask].last_day_first_firstD_free.sum()==0 and match[mask].last_day_first_volumeD_free.sum()==2
assert abs(match[mask].change_pct.median()+.54856)<.0001
assert round(match[mask].sale.median())==4682
assert (match[mask].transfer.median()==162600000)
tot=load('same_history').sum()
assert [tot.markets,tot.gap,tot.warn_put,tot.warn_trade_from_pay,tot.all_inquiries,tot.no_gap]==[3000,390,350,350,796,446]
assert tot.common_predictors==87 and tot.weekly_dates==117
save(pd.DataFrame([dict(policy=key,matched=mask.sum(),timely_inquiries_in_matched_set=tot.warn_put,
    median_unpaid_usd=(1010000000-obj.principal_paid[mask]).median(),
    median_transfer_usd=(sale.reserve_usd[mask]-obj.reserve_usd[mask]).median(),
    median_btc_sold=obj.btc_sold[mask].median(),full_payments=(obj.stop[mask]==0).sum())
    for key,obj in [('near',near),('release',release),('last_day',sale)]]),'11')
exp=load('paired_exposure').query('day==273 and left=="near" and right=="year" and opening_shares==439771111').iloc[0]
assert (exp.both,exp.right_only,exp.neither,exp.right_less)==(2610,377,13,2608)
assert np.isclose(exp['median'],-10.080364839)
assert exp.extra_shares==49618254 and round(exp.extra_cash_usd/1.e6)==2848
columns='endpoint model budget cases events openings unmatched late hits opens coverage precision loss'.split()
pay=pd.DataFrame([at('pay','pay'+k) for k in 'ABCD'])
assert (pay.events==20042).all() and list(pay.hits)==[12899,14187,12868,17674]
save(pay[columns],'12')
trades=pd.DataFrame([at('first','firstD'),at('first','volumeD'),at('cross','crossD'),at('cross','volumeD')])
assert list(trades.hits)==[2941,3758,9794,12806] and list(trades.events)==[16620,16620,16889,16889]
assert list(trades.unmatched)==[3992,11876,16889,32886]
save(trades[columns],'13')
s=ordinary(load('first_sales')).query('model=="firstD"').set_index('purpose')
assert s.loc['all','eligible']==10620 and s.loc['no_cross','hits']==46 and s.loc['no_cross','sales']==1622
assert s.loc['principal','sales']==10620
assert tuple(s.loc[['reserve','repurchase'],'eligible'])==(0,0)
def comp(c):
    return ci.query('contrast==@c').set_index('budget').loc[['free','75','125']].reset_index()
save(pd.concat([comp(c) for c in ('payB-payA','payD-payC','interaction')])[['contrast','budget','estimate','lo','hi']],'E1')
save(pd.DataFrame([at('pay',key,b) if key!='payD_random' else at('pay','payD','random'+b)
    for key in ('payC','payD','payD_random','faceD','paceD') for b in ('75','125')])[columns],'E2')
print('Checked 75 blocks, 28 ordinary scoring specifications, the matched payment alternatives and the exposure calculation. Wrote Tables 11–13 and E1–E2.')
cash=load('cushion').query('model=="payD" and (cash_m>1010 or (cash_m==847.4 and mode=="add"))').sort_values(['cash_m','mode'])
assert list(cash.put)==[7403,0,0,0,0]
assert list(cash.late_shortfall)==[13136,19174,23077,19017,23096]
assert list(cash.interest)==[90,84,1389,94,1491]
assert (cash.all_shortfalls==cash.put+cash.late_shortfall).all()
save(cash[['cash_m','mode','n','put','late_shortfall','all_shortfalls','interest']],'E3')
print('Verified additional cash sensitivity, Table E3.')

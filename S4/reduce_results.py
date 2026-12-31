"""Aggregate full registered results without pooling families. No new simulation."""
import numpy as np, pandas as pd, sys, json, hashlib
from pathlib import Path
home=Path(__file__).resolve().parent
reg=json.loads((home/'frozen'/'seeds.json').read_text())
families=list(dict.fromkeys(s['family'] for s in reg))
dates={0:'',7:'lag7_',14:'lag14_'}
primary=['basic','uses']
def ratio(a,b):
    return a/b if b else np.nan
def collect(folder,out):
    out.mkdir(exist_ok=True,parents=True)
    results={}
    def emit(name,**vals):results.setdefault(name,[]).append(vals)
    def write(frame,name):
        frame.to_csv(out/(name+'.csv'),index=False,float_format='%.10g',lineterminator='\n')
    decisions=pd.read_csv(folder/'decisions.csv')
    assert len(decisions)==36
    def get(f,what,lag=0):
        suffix='.csv.gz' if what in ('secondary_openings','secondary_path_loss','financial') else '.csv'
        return pd.concat([pd.read_csv(folder/(f+'_'+str(i)+'_'+dates[lag]+what+suffix)).assign(rep=i) for i in [1,2,3]],ignore_index=True)
    def stats(g):
        t=g.sum(numeric_only=True)
        ans={key:int(t[key]) for key in ['paths','alerts','timely','events','false','late','missed','before_first','lead1','lead30','renew','uncertain','windows','signals','positive_windows','positive_signals','competing','flagged_competing']}
        loss=t.false+0.10*t.alerts+0.15*t.renew+5*t.missed
        assert abs(loss/t.paths-g.loss_per_path.mean())<1e-6
        assert t.timely+t.late+t.false==t.alerts and t.timely+t.missed==t.events
        ans.update(loss=loss/t.paths,recall=ratio(t.timely,t.events),precision=ratio(t.timely,t.alerts),
                   weekly_precision=ratio(t.positive_signals,t.signals),weekly_recall=ratio(t.positive_signals,t.positive_windows),
                   openings_per_case=t.alerts/t.paths,never=5*t.events/t.paths,burden=t.burden/t.paths,
                   breakeven_vs_none=ratio(t.burden,t.timely),at_least_30d=ratio(t.lead30,t.events))
        if g.endpoint.iloc[0]=='sale':
            ans.update(earliest=ratio(t.before_first,t.events),earliest_of_timely=ratio(t.before_first,t.timely),
                       share_left=ratio((g.avg_fraction_left*g.timely).sum(),t.timely))
        else:ans.pop('before_first')
        return ans
    for f in families:
        n=3000 if f=='ordinary' else 1500
        k=1 if f=='contingent' else 12
        print('Summarizing',f,flush=True)
        cash=get(f,'financial')
        assert len(cash)==8*n*k
        assert not cash.duplicated(['rep','branch','parent','day']).any()
        assert (cash.btc_sold<=853500.001).all()
        terminal=cash[cash.day==722].copy()
        assert ((terminal.stop_day>0)==(terminal.stop_reason>0)).all()
        for (day,q),a in cash.groupby(['day','branch'],sort=False):
            assert len(a)==n
            emit('financial',family=f,day=day,as_of=(pd.Timestamp('2026-12-16')+pd.Timedelta(days=int(day))).date().isoformat(),
                policy=q,cases=n,stops=a.stop_day.gt(0).sum(),principal=a.stop_reason.eq(3).sum(),interest=a.stop_reason.eq(1).sum(),
                other_payment=a.stop_reason.eq(2).sum(),preferred_omissions=a.preferred_omitted_usd.gt(0).sum(),
                preferred_omissions_no_stop=(a.preferred_omitted_usd.gt(0)&a.stop_day.eq(0)).sum(),
                median_common_issued=a.common_issued.median(),mean_common_issued=a.common_issued.mean(),
                p10_common=a.common_issued.quantile(.1),p90_common=a.common_issued.quantile(.9),
                median_BTC_sold=a.btc_sold.median(),mean_BTC_sold=a.btc_sold.mean(),p90_BTC_sold=a.btc_sold.quantile(.9),
                any_BTC_sold=a.btc_sold.gt(0).sum(),median_net_common_USD=a.net_common_usd.median(),
                median_unpaid_if_stopped_USD=a.loc[a.stop_day.gt(0),'unmet_usd'].median())
        for (day,reason),a in terminal.groupby(['stop_day','stop_reason']):
            emit('stop_dates',family=f,stop_day=day,stop_date=(pd.Timestamp('2026-12-16')+pd.Timedelta(days=int(day))).date().isoformat() if day>0 else '',
                 reason={0:'no stop',1:'interest',2:'required outflow',3:'principal'}[reason],count=len(a),median_uncovered_USD=a.unmet_usd.median())
        cases=get(f,'secondary_path_loss')
        opens=get(f,'secondary_openings')
        key=['rep','parent','branch','endpoint','model']
        assert not cases.duplicated(key).any()
        assert (opens.groupby(key,sort=False).review_day.diff().dropna()>90).all()
        assert (opens.timely==(opens.episode_lead>=7)).all()
        assert np.max(np.abs(cases.loss-cases.false-5*cases.missed-.1*cases.alerts-.15*cases.renew))<1.e-6
        a=cases[cases.model.isin(primary)]
        assert len(a)==4*n*k
        assert (a.alerts<=3).all()
        qa=opens[opens.model.isin(primary)].groupby(key).agg(opened=('order','size'),useful=('timely','sum'))
        check=a.set_index(key).join(qa,how='left').fillna(0)
        assert (check.opened==check.alerts).all() and (check.useful==check.timely).all()
        pairedpay=a[a.endpoint=='pay'].merge(terminal[['rep','parent','branch','stop_day','stop_reason']],on=['rep','parent','branch'],validate='many_to_one')
        assert (pairedpay.events==pairedpay.stop_day.gt(0).astype(int)).all()
        for (model,reason),v in pairedpay.groupby(['model','stop_reason']):
            emit('payment_causes',family=f,model=model,reason=int(reason),cases=len(v),caught=v.timely.sum(),missed=v.missed.sum(),
                 unmatched=v.false.sum(),openings=v.alerts.sum())
        for (e,m),v in opens.groupby(['endpoint','model']):
            z=v[v.timely].episode_lead
            emit('lead_times',family=f,endpoint=e,model=m,openings=len(v),timely=len(z),p10=z.quantile(.1),q1=z.quantile(.25),
                 median=z.median(),q3=z.quantile(.75),p90=z.quantile(.9),days_7_29=(z<30).sum(),days_30_59=z.between(30,59).sum(),
                 days_60_90=(z>=60).sum(),days_84_90=(z>=84).sum())
        if k==12:
            # Paired diagnostic at the first put. Both policies use identical pre-put financing.
            first=cash[cash.day==273]
            tw=first[first.branch=='late_receipt'].set_index(['rep','parent']).sort_index()
            on=first[first.branch=='last_day'].set_index(['rep','parent']).sort_index()
            for field in ['common_issued','net_common_usd','btc_sold']:
                assert (tw[field]==on[field]).all()
            stop1=on.stop_day.gt(0);stop2=tw.stop_day.gt(0);diff=stop2&~stop1
            assert not (stop1&~stop2).any()
            for m in ['basic','uses','access','prim']:
                fo=opens[(opens.model==m)&(opens.endpoint=='pay')&opens.review_day.between(183,266)]
                b,c=(fo[fo.branch==b].set_index(['rep','parent']).sort_index() for b in ['last_day','late_receipt'])
                assert b.index.is_unique and b.index.equals(c.index)
                assert (b.review_day==c.review_day).all() and (b.score==c.score).all()
                paired=diff[diff].index.intersection(b.index)
                assert c.loc[paired].timely.all() and (b.loc[paired].episode_lead==0).all()
                emit('first_put_pairs',family=f,model=m,parents=n,earlier_stops=stop1.sum(),later_stops=stop2.sum(),
                     additional_stops=diff.sum(),additional_stops_below_8535=(diff&(tw.btc_sold<8535)).sum(),
                     matched_alerts=len(b),identified_difference_cases=len(paired),
                     identified_below_8535=(tw.loc[paired].btc_sold<8535).sum(),
                     median_unmet_USD=tw.loc[diff].unmet_usd.median())
        for lag in dates:
            perf=get(f,'performance',lag)
            cmp=get(f,'contrasts',lag)
            parents=get(f,'parents',lag)
            for (e,m),v in perf.groupby(['endpoint','model']):
                assert len(v)==3 and v.paths.sum()==n*k
                if e=='pay':assert v.events.sum()==terminal.stop_day.gt(0).sum()
                if lag==0:
                    paths=cases[(cases.endpoint==e)&(cases.model==m)]
                    for col in ['timely','events','false','alerts','missed','lead1','lead30','uncertain']:assert paths[col].sum()==v[col].sum()
                emit('performance',family=f,delay=lag,endpoint=e,model=m,**stats(v))
            for (e,m,q),v in get(f,'policy',lag).groupby(['endpoint','model','branch'],sort=False):
                emit('policies',family=f,delay=lag,endpoint=e,model=m,policy=q,**stats(v))
            for (e,c),v in cmp.groupby(['endpoint','contrast']):
                for _,r in v.iterrows():
                    emit('replicates',family=f,delay=lag,**r.to_dict())
                info=v[['A_loss','B_loss','delta','alert_A','alert_B','delta_min1','delta_min30','optimistic_delta','adverse_delta','delta_lower_convention','burden_delta','gain_in_timely']].mean().to_dict()
                emit('comparisons',family=f,delay=lag,endpoint=e,contrast=c,**info,
                     smallest_event_n=v.event_parents.min(),smallest_pooled_n=v.flagged_A.min(),smallest_dated_n=v.flagged_B.min(),
                     rep_low=v.delta.min(),rep_high=v.delta.max())
            for (e,m,ratio_),v in get(f,'cost',lag).groupby(['endpoint','model','ratio']):
                emit('costs',family=f,delay=lag,endpoint=e,model=m,weight=ratio_,loss=v.loss.mean(),never=v.never.mean())
            if k>1:
                for (e,q),v in get(f,'drop',lag).groupby(['endpoint','omitted']):
                    emit('omissions',family=f,delay=lag,endpoint=e,omit=q,delta=v.delta.mean(),min_rep=v.delta.min(),max_rep=v.delta.max(),reversals=(v.delta>=0).sum())
            for e in ['pay','sale']:
                for i in [1,2,3]:
                    v=parents[(parents.endpoint==e)&(parents.rep==i)]
                    lhs=v[v.model=='basic'].set_index('parent').sort_index()
                    rhs=v[v.model=='uses'].set_index('parent').sort_index()
                    assert len(lhs)==len(rhs)==n//3
                    assert np.max(np.abs(lhs.events-rhs.events))<1e-9
                    r=cmp[(cmp.rep==i)&(cmp.endpoint==e)&(cmp.contrast=='cash_vs_basic')].iloc[0]
                    assert abs((rhs.loss-lhs.loss).mean()-r.delta)<1.e-7
                    assert (lhs.events>0).sum()==r.event_parents and (lhs.alerts>0).sum()==r.flagged_A and (rhs.alerts>0).sum()==r.flagged_B
        for (e,m),v in get(f,'secondary_performance').groupby(['endpoint','model']):
            emit('benchmarks',family=f,endpoint=e,model=m,**stats(v))
        for (e,c),v in get(f,'secondary_contrasts').groupby(['endpoint','contrast']):
            emit('secondary_contrasts',family=f,endpoint=e,contrast=c,delta=v.delta.mean(),best_rep=v.delta.min(),worst_rep=v.delta.max(),preferred_replicates=(v.delta<0).sum())
        for (e,cost,grp),v in get(f,'secondary_cost_frontier').groupby(['endpoint','ratio','group']):
            emit('tuned_frontier',family=f,endpoint=e,miss_cost=cost,group=grp,model=v.model.iloc[0],loss=v.loss.mean(),never=v.never.mean(),reviews=v.reviews.mean())
        for (e,box),v in get(f,'secondary_prim_boxes').groupby(['endpoint','box']):
            ne=get(f,'performance').query("model=='uses' & endpoint==@e").positive_windows.sum()
            emit('prim_boxes',family=f,endpoint=e,box=box,members=v.members.sum(),events=v.events.sum(),distinct_markets=v.distinct_parents.sum(),
                precision=ratio(v.events.sum(),v.members.sum()),coverage=ratio(v.events.sum(),ne),rule=v.rule.iloc[0])
        for (e,rid),v in get(f,'secondary_prim_stability').groupby(['endpoint','replica']):
            emit('prim_stability',family=f,endpoint=e,refit=rid,jaccard_mean=v.jaccard.mean(),min_rep=v.jaccard.min(),max_rep=v.jaccard.max())
        for label,unit,denom in [('robustness','definition','windows'),('subsets','group','eligible')]:
            for (e,m,q),v in get(f,label).groupby(['endpoint','model',unit]):
                emit(label,family=f,endpoint=e,model=m,definition=q,eligible=v[denom].sum(),events=v.events.sum(),
                     flagged=v.flagged.sum(),correct=v.caught.sum(),recall=ratio(v.caught.sum(),v.events.sum()),precision=ratio(v.caught.sum(),v.flagged.sum()))
    for name,rows in results.items():write(pd.DataFrame(rows),name)
    grid=decisions.copy()
    grid.delay=grid.delay.map({'usual':0,'_lag7':7,'_lag14':14})
    c=pd.DataFrame(results['comparisons']).query('contrast=="cash_vs_basic"')
    grid=grid.merge(c[['family','delay','endpoint','A_loss','B_loss','alert_A','alert_B','smallest_event_n','smallest_pooled_n','smallest_dated_n']],on=['family','delay','endpoint'])
    grid['gain_pct']=100*(1-grid.B_loss/grid.A_loss)
    assert np.allclose(grid.B_loss-grid.A_loss,grid.loss_delta,atol=1e-7)
    grid['exclusion_check']=np.where(grid.max_drop_delta.isna(),'single policy',np.where(grid.max_drop_delta>=0,'reversal','pass'))
    grid['naive_check']=np.where(grid.delay>0,'usual schedule only',np.where(grid.worst_against_naive<0,'pass','fail'))
    write(grid,'decision_grid')
    print('Complete. All aggregate identities passed.')
if __name__=='__main__':
    collect(Path(sys.argv[1]) if len(sys.argv)>1 else home/'final'/'blocks',Path(sys.argv[2]) if len(sys.argv)>2 else home/'summary')

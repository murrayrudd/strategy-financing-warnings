"""Exploratory, descriptive gross Bitcoin exposure. No shareholder return is estimated."""
from study import *
from itertools import combinations
def trial(rep):
    check();allocate('base')
    tape,policies=m.independent(inputs('ordinary',rep))
    dfs=[]
    for q in policies:
        h=m.run(tape,q)
        for d in [m.PUT,m.T]:
            r=h['snap'][d]
            df=pd.DataFrame(dict(rep=rep,market=tape['ids'],policy=q.name,day=d,stop=r['stop'],
                issued=r['shares'],btc_sold=h['flow']['sale'][:d+1].sum(axis=0),
                cash_usd=r['cash']/100,reserve_usd=r['reserve']/100,principal_paid=r['principal']/100,
                missed_distributions=r['missed']/100,retired_strc=r['retired'],pending_usd=r['pending']/100))
            dfs.append(df)
    return pd.concat(dfs,ignore_index=True)
if __name__=='__main__':
    out=Path(sys.argv[1])
    w=pd.read_csv(ROOT/'S4/boundary/baseline/data/weekly.csv')
    # Sep 30 10-Q cover at Oct 25. SEC 0001050446-26-000060. Only subsequent ATM shares included.
    n0=402714357+19640250+int(w.loc[w.period_end>'2026-10-25','mstr_shares'].sum())
    print('Opening share proxy',n0)
    with ProcessPoolExecutor(3) as pool:frame=pd.concat(list(pool.map(trial,range(1,4))),ignore_index=True)
    assert len(frame)==72000
    frame['sats']=1.e8*(853500-frame.btc_sold)/(n0+frame.issued)
    frame['open_sats']=1.e8*853500/n0
    frame['change_pct']=100*(frame.sats/frame.open_sats-1)
    frame.to_csv(out/'exposure.csv.gz',index=False,float_format='%.12g',compression=dict(method='gzip',mtime=0))
    pairs=[]
    for day,g in frame.groupby('day'):
        for i,j in combinations(g.policy.unique(),2):
            idx=['rep','market']
            a=g[g.policy==i].set_index(idx).sort_index()
            b=g[g.policy==j].set_index(idx).sort_index()
            assert a.index.equals(b.index)
            ok=(a.stop==0)&(b.stop==0)
            assert np.allclose(a.principal_paid[ok],b.principal_paid[ok])
            for n in [400000000,n0,475000000]:
                def frac(x):
                    return (853500-x.btc_sold[ok])/(n+x.issued[ok])
                u,v=frac(a),frac(b)
                if (u==0).any():raise ValueError('Undefined paired ratio')
                delta=100*(v/u-1)
                pairs.append(dict(day=day,opening_shares=n,left=i,right=j,both=ok.sum(),
                   left_only=((a.stop==0)&(b.stop>0)).sum(),right_only=((b.stop==0)&(a.stop>0)).sum(),
                   neither=((a.stop>0)&(b.stop>0)).sum(),right_less=(delta<0).sum(),same=(delta==0).sum(),
                   left_sats=np.median(1e8*u),right_sats=np.median(1e8*v),q1=delta.quantile(.25),
                   median=delta.median(),q3=delta.quantile(.75),extra_shares=(b.issued[ok]-a.issued[ok]).median(),
                   extra_cash_usd=(b.cash_usd[ok]-a.cash_usd[ok]).median(),extra_sales=(b.btc_sold[ok]-a.btc_sold[ok]).median()))
    pd.DataFrame(pairs).to_csv(out/'paired_exposure.csv',index=False,float_format='%.11g')

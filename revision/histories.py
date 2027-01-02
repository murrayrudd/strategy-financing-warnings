"""Post hoc observational equivalence check. Policies are unavailable to the analyst."""
from study import *
def one(r):
    check();allocate('base')
    d=m.DATES
    t,ps=m.independent(inputs('ordinary',r))
    xs={};spots={};stop={}
    for q in [u for u in ps if u.name in ('near','release','last_day')]:
        h=m.run(t,q)
        xs[q.name]=features(t,h,0)
        stop[q.name]=h['stop']
        if q.name=='last_day': assert np.all(h['flow']['sale'][:m.PUT-1]==0)
        spots[q.name]=h['flow']['sale'][:m.PUT+1].sum(axis=0)
    sel=spots['last_day']>0
    assert np.all(spots['release']==0) and np.all(spots['near']==0)
    for nm in ['release','last_day']:
        for field in m.USE:
            assert np.array_equal(xs[nm][field][:,d<=m.PUT-7],xs['near'][field][:,d<=m.PUT-7])
    fitted=json.loads((out/'fixed.json').read_text())
    b=xs['near'];pred=m.predict_linear(b,fitted['models']['payD'])
    cut=fitted['thresholds']['pay_payD']['free'][0][0]
    act=m.activate(pred>=cut)[0];dates=np.r_[d,10**6][act]
    hits=((dates>=m.PUT-90)&(dates<=m.PUT-7)).any(1)
    nm=xs['last_day']
    # Sale on PUT - 1. Test which payment warnings also give seven days before the trade.
    early=((dates>=m.PUT-91)&(dates<=m.PUT-8)).any(1)
    assert np.array_equal(sel,stop['near']==m.PUT)
    assert np.array_equal(early[sel],hits[sel])
    # No other required-payment shortfall in these windows under the two rescues.
    assert all(np.all((stop[q][hits]==0)|(stop[q][hits]>m.PUT+90)) for q in ['release','last_day'])
    return [r,len(sel),sel.sum(),hits[sel].sum(),early[sel].sum(),len(m.USE),int((d<=m.PUT-7).sum()),hits.sum(),(hits&~sel).sum()]
if __name__=='__main__':
    out=Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:group=list(pool.map(one,range(1,4)))
    df=pd.DataFrame(group,columns=['rep','markets','gap','warn_put','warn_trade_from_pay','common_predictors','weekly_dates','all_inquiries','no_gap'])
    print(df);df.to_csv(out/'same_history.csv',index=False)

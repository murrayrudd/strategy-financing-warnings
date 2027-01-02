"""Post hoc cash sensitivity only. Keep the date, permissions, price paths and all claims fixed.
The levels straddle full face and include round cash amounts above the first claim.
No later transaction, trade, firm policy or payment outcome enters the fitted models.
"""
from study import *
def simulate(args):
    r,allocation,level=args
    check()
    spec=inputs('ordinary',r)
    t,ps=m.independent(spec)
    t['tenders'][0]=1.
    t['actual']=t['tenders'][0]
    CASH['perturb']=level*1.e6
    allocate('perturb')
    if allocation=='add':
        engine.R=panel.R=RR
        panel.R0=R0
    fitted=json.loads((out/'fixed.json').read_text())
    data_rows=[]
    for pol in ps:
        h=m.run(t,pol)
        x,y=data(t,h,0)
        assert np.allclose(x['reported_cash'][:,0],float(level))
        assert np.allclose(h['cum']['cash'][0]/100,level*1.e6)
        assert np.allclose(h['cum']['res'][0]/100,RR-(level*1.e6-OLD) if allocation=='move' else RR)
        scores=scorelist(fitted['models'],x,True)
        for k in ['payC','payD']:
            cut=fitted['thresholds']['pay_'+k]['free'][0][0]
            sc=scores[k]
            o=obj(y,'pay')
            stats,_,lead,when=m.decisions(sc>=cut,o)
            day=np.r_[D,99999][when]
            early=((day>=m.PUT-90)&(day<=m.PUT-7)).any(axis=1)
            stop=y['stop']
            first=stop==m.PUT
            data_rows.append(dict(rep=r,policy=pol.name,model=k,mode=allocation,cash_m=level,
                n=len(first),put=int(first.sum()),warned=int((early&first).sum()),inquiries=int(early.sum()),
                late_shortfall=int((stop>m.PUT).sum()),all_shortfalls=int((stop>0).sum()),
                reviews=int(stats["alerts"].sum()),loss=stats["loss"].sum(),
                interest=int((h["code"]==1).sum()),other=int((h["code"]==2).sum()),
                principal=int((h["code"]==3).sum()),omitted=int((h["snap"][m.T]["missed"]>0).sum())))
    return data_rows
if __name__=='__main__':
    out=Path(sys.argv[1])
    jobs=[(r,a,level) for r in range(1,4) for a in ['move','add'] for level in [847.4,1010,1080,1140]]
    with ProcessPoolExecutor(5) as pool:
        frame=pd.DataFrame([d for result in pool.map(simulate,jobs) for d in result])
    frame.to_csv(out/'cushion_by_policy.csv',index=False,float_format='%.10g')
    u=frame.groupby(['mode','cash_m','model'],as_index=False).sum(numeric_only=True).drop(columns='rep')
    assert (u.all_shortfalls==u.interest+u.other+u.principal).all()
    u.loss/=u.n
    u.to_csv(out/'cushion.csv',index=False,float_format='%.10g')
    assert (u.n==36000).all() and (u[u.cash_m==847.4].put==7403).all()
    assert (u[u.cash_m==847.4].all_shortfalls==pd.read_csv(out/'performance.csv').query("sample=='cash' and tender==100 and opening=='base' and model=='payD'").iloc[0].events).all()
    print(u.to_string(index=False))

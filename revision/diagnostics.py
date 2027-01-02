"""Exploratory checks specified after examining the extension. No additional fitting."""
from study import *
import inspect
def run1(r):
    check()
    new=json.loads((out/'fixed.json').read_text())
    c=json.loads((ROOT/'analysis/results/estimates.json').read_text())['horizons']['pay']
    d=json.loads((ROOT/'S4/boundary/results/models.json').read_text())['pay']['uses']
    dd=json.loads((ROOT/'S4/boundary/results/operating.json').read_text())['pay']['thresholds']['uses']
    t,ps=m.independent(inputs('ordinary',r))
    a=[]
    special=[]
    for j,q in enumerate(ps):
        h=m.run(t,q);x,y=data(t,h,0)
        active=obj(y,'pay')
        v=[]
        for key,old,cut in [('C',c,c['threshold']),('D',d,dd)]:
            ref=new['models']['pay'+key];ncut=new['thresholds']['pay_pay'+key]['free'][0][0]
            z=xset(x,key)
            for model,threshold in [(old,cut),(ref,cut),(ref,ncut)]:
                sc=m.predict_linear(z,model)
                v.append(summarize(sc,threshold,active,y,'pay')[:,:6])
        a.append(v)
        # Hand check independent of vectorized match routine for every tenth path
        for ep in ['first','pay','cross']:
            name=ep+'D';score=m.predict_linear(x,new['models'][name])
            cut=new['thresholds'][ep+'_'+name]['free'][0][0]
            meas=summarize(score,cut,obj(y,ep),y,ep)
            for i in range(0,1000,10):
                acts=[];sales=h['flow']['sale'][:,i]
                when=np.flatnonzero(sales>0)
                start=when[0] if len(when) else 0
                assert start==y['first_day'][i]
                early=y['stop'][i]
                if ep=='pay':ev=[early] if early else []
                elif ep=='first':ev=[start] if start else []
                else:
                    ev=[];low=90
                    zsale=sales.cumsum()
                    for u in range(1,early if early else m.T+1):
                        b=max(0,u-90);stock=q.initial_btc-zsale[max(0,m.vintage(0)[b][0])]
                        hit=stock>0 and zsale[u]-zsale[b]>=.01*stock
                        if hit and low>=90:ev.append(u)
                        low=0 if hit else low+1
                times=[]
                for k,day in enumerate(D):
                    if early and day>=early:break
                    if ep=='first' and start and m.vintage(0)[day][0]>=start:break
                    if score[i,k]>=cut and (not acts or day>acts[-1]+90):
                        acts.append(day)
                        times.append(min([u-day for u in ev if 0<u-day<=90] or [0]))
                        if len(acts)==3:break
                assert (meas[i,:5]==[len(ev),sum(l>=7 for l in times),len(acts),times.count(0),sum(0<l<7 for l in times)]).all()
        if q.name in ('restore','retire'):
            # Gate only the start of this activity. All calendar and funding mechanics remain in force.
            src=inspect.getsource(engine.run)
            for start in [0,30,90,180]:
                stage=src.replace("if q.repurchase!='none' and day.weekday()",f"if d>={start} and q.repurchase!='none' and day.weekday()").replace('if q.refill and first_open:',f'if d>={start} and q.refill and first_open:')
                ns=dict(vars(engine))
                exec(compile(stage,'<start-date sensitivity>','exec'),ns)
                h2=ns['run'](t,q)
                if start==0:assert np.array_equal(h['flow']['sale'],h2['flow']['sale'])
                x2,y2=data(t,h2,0)
                for key in ['firstD','volumeD']:
                    sc=m.predict_linear(x2,new['models'][key])
                    cut=new['thresholds']['first_'+key]['free'][0][0]
                    row=summarize(sc,cut,obj(y2,'first'),y2,'first')
                    f=y2['first_day'];assert not ((f>0)&(f<start)).any()
                    special.append(dict(rep=r,policy=q.name,start=start,rule=key,cases=len(row),events=int(row[:,0].sum()),eligible=int((f>=7).sum()),hits=int(row[:,1].sum()),opens=int(row[:,2].sum()),false=int(row[:,3].sum()),late=int(row[:,4].sum()),renew=int(row[:,5].sum())))
    return np.mean(a,axis=0),special
def interval(z):
    lo,hi=np.quantile(z.mean(0)[1:],[.025,.975])
    return [z[:,0].mean(),lo,hi]
if __name__=='__main__':
    out=Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:values=list(pool.map(run1,range(1,4)))
    res=[];comp=[]
    for r,(a,s) in enumerate(values,1):
        res.extend(s)
        w=np.vstack([np.ones(1000),np.random.default_rng(inputs('ordinary',r)['bootstrap_seed']).multinomial(1000,np.full(1000,.001),2000)])/1000
        comp.append(w@a)
    v=np.stack(comp).transpose(0,2,1,3)
    rows=[]
    for i,key in enumerate(['previous','refit_previous_cut','refit_new_cut']):
        def score(k):
            E,H,O,U,L,N=np.moveaxis(v[:,:,i+k],-1,0)
            return 5*(E-H)+U+.1*O+.15*N,O,5*E
        C,oc,zero=score(0);D1,od,z=score(3)
        assert np.allclose(zero,z)
        matched=np.minimum(oc,od)
        rows.append([key,oc[:,0].mean(),od[:,0].mean(),*interval(D1-C),*interval((D1-z)*matched/od-(C-zero)*matched/oc)])
    pd.DataFrame(rows,columns='version reviews_C reviews_D diff lo hi equal_diff equal_lo equal_hi'.split()).to_csv(out/'thresholds.csv',index=False)
    pd.DataFrame(res).to_csv(out/'delayed.csv',index=False)
    print('Verified 10800 case-objective records, including independent crossing dates, and unshifted sale traces.')

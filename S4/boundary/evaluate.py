"""Score locked warnings. No estimation or retuning in this module."""
from scoring import *
def compact_case(a):
    return {k:v for k,v in a.items() if k in ('loss','burden','missed','uncertain','events','timely','alerts','false','renew','lead30','lead1')}
def combined(m,sc,o):
    a=compact_case(decisions(sc>=m['lo'],o)[0]);b=compact_case(decisions(sc>=m['hi'],o)[0])
    w=m['weight']
    return {k:a[k]*w+b[k]*(1-w) for k in a}
def boot_idx(n,seed):
    return np.random.default_rng(seed).integers(0,n,size=(2000,n),dtype='int32')
def ci(v,boot):
    r=v[boot].mean(axis=1)
    return np.quantile(r,[.025,.975])
def contrast(a,b,n,idx,endpoint,label):
    # Compare B minus A. Preserve all branches and all dates of each resampled parent.
    count=lambda k,q:np.count_nonzero(q[k].reshape(-1,n).sum(axis=0)>0)
    before,after=a['loss'],b['loss']
    v=(after-before).reshape(-1,n).mean(axis=0)
    lo,hi=ci(v,idx)
    dcost=b['burden'].mean()-a['burden'].mean()
    benefit=a['missed'].mean()-b['missed'].mean()
    ratio=dcost/benefit if abs(benefit)>1e-12 else np.nan
    return dict(endpoint=endpoint,contrast=label,parents=n,event_parents=count('events',a),
           flagged_A=count('alerts',a),flagged_B=count('alerts',b),A_loss=before.mean(),B_loss=after.mean(),
           delta=v.mean(),lo=lo,hi=hi,alert_A=a['alerts'].mean(),alert_B=b['alerts'].mean(),
           gain_in_timely=benefit,burden_delta=dcost,break_even=ratio,
           delta_lower_convention=(after-b['uncertain']-before+a['uncertain']).mean(),
           optimistic_delta=(after-b['uncertain']-before).mean(),
           adverse_delta=(after-before+a['uncertain']).mean(),
           delta_min1=dcost+RATIO*(a['lead1'].mean()-b['lead1'].mean()),
           delta_min30=dcost+RATIO*(a['lead30'].mean()-b['lead30'].mean()))
def budget_match(a,b,n,idx,endpoint):
    # Outcome-blind adjustment for unequal average review counts. Reduce the more active
    # strategy by randomly running it on whole cases with the indicated probability.
    # No score thresholds are changed. This is a workload sensitivity, not a deployed rule.
    target=min(a['alerts'].mean(),b['alerts'].mean())
    def weight(q):
        share=target/q['alerts'].mean() if q['alerts'].sum()>0 else 1.
        return {k:v*share+(1-share)*({'loss':RATIO*q['events'],'events':q['events'],
             'missed':q['events']}.get(k,0)) for k,v in q.items()}
    weighted_a,weighted_b=weight(a),weight(b)
    result=contrast(weighted_a,weighted_b,n,idx,endpoint,'equal_volume')
    def sampled(q):
        r=lambda k:q[k].reshape(-1,n).mean(axis=0)[idx].mean(axis=1)
        return r('alerts'),r('loss'),r('events')*RATIO
    u,v,w=sampled(a);s,t,r=sampled(b)
    tau=np.minimum(u,s)
    effect=(r+(t-r)*tau/np.maximum(1e-15,s))-(w+(v-w)*tau/np.maximum(1e-15,u))
    result['lo'],result['hi']=np.quantile(effect,[.025,.975])
    return result
def score_panel(x,y,pols,ids,model_dir,output,tag,boot_seed=512661,ablate=False,raw=False):
    n=len(ids);m=len(pols)
    assert len(x['price'])==m*n
    trained=readfile(model_dir,'models');op=readfile(model_dir,'operating')
    bidx=boot_idx(n,boot_seed)
    regs=[];comparisons=[];slices=[];stability=[];alerts=[];counts=[];sensitivity=[];histories=[];cases=[];costs=[]
    output=Path(output)
    def emit(key,rows):
        if rows:table(output/(tag+'_'+key+'.csv'),pd.DataFrame(rows))
    def pathdata(endpoint,model,z,a):
        out=pd.DataFrame(dict(endpoint=endpoint,model=model,branch=np.repeat([q.name for q in pols],n),
                             parent=np.tile(ids,m),**compact_case(a)))
        cases.append(out)
    choices=pd.read_csv(Path(model_dir)/'cost_choices.csv',float_precision='round_trip')
    for end in ('sale','pay'):
        o=normalize(y,end);fit=trained[end];lock=op[end];sc=scores(x,fit)
        base=lock['baseline'];aug=lock['augmented']
        results={}
        sc['always']=sc['all']
        for k,h in sc.items():
            if ablate and k not in (base,aug,'access','monitor','prim','tag','mandate','target','internal'):continue
            threshold=lock['thresholds'].get(k,.5)
            a,sel,el,dates=decisions(h>=threshold,o,10 if k=='always' else CAP)
            results[k]=a
            full=stats(a,sel,el,o,end)
            regs.append(dict(endpoint=end,model=k,threshold=threshold,**full))
            if k in (base,aug,'prim','access','monitor','tag','mandate','target','internal','uses'):
                for j,rule in enumerate(pols):
                    part=slice(j*n,(j+1)*n)
                    slices.append(dict(endpoint=end,model=k,branch=rule.name,**stats(a,sel,el,o,end,part)))
            if not ablate and k in (base,aug,'prim','uses','access','monitor','target','mandate','tag','internal','recent','put90'):
                pathdata(end,k,dates,a)
                ii,jj=np.where(dates<RCOUNT)
                zz=dates[ii,jj]
                e=el[ii,jj]
                alerts.append(pd.DataFrame(dict(endpoint=end,model=k,branch=np.array([q.name for q in pols])[ii//n],
                    parent=ids[ii%n],review_day=DATES[zz],order=jj+1,episode_lead=e,timely=e>=7,
                    forward_hit=o['truth'][ii,zz],competing=o['comp'][ii,zz],score=h[ii,zz])))
            if k in (aug,base,'prim','monitor','put90','recent') and not ablate:
                for criterion,truth,ok in ([
                    ('0.5pct',y['low05'],y['live']),('2pct',y['high2'],y['live']),('5pct',y['high5'],y['live']),
                    ('fixed8535',y['fixed'],y['live']),('1pct',y['sale'],y['live'])] if end=='sale' else [('payment',y['pay'],y['live'])])+[
                    ('180d',y[end+'180'],y['eligible180']),('365d',y[end+'365'],y['eligible365'])]:
                    pred=sel&ok
                    sensitivity.append(dict(endpoint=end,model=k,definition=criterion,windows=ok.sum(),
                         flagged=pred.sum(),events=truth.sum(),caught=(pred&truth).sum(),
                         precision=divide((pred&truth).sum(),pred.sum()),recall=divide((pred&truth).sum(),truth.sum())))
                flag=h>=threshold
                for j,d in enumerate(DATES):
                    ok=o['valid'][:,j];truth=o['truth'][:,j]
                    counts.append(dict(endpoint=end,model=k,review=mark_time(d),eligible=ok.sum(),
                                         events=truth.sum(),signals=sel[:,j].sum(),caught=(sel[:,j]&truth).sum()))
        def con(ka,kb,s):comparisons.append(contrast(results[ka],results[kb],n,bidx,end,s))
        con(base,aug,'selected')
        comparisons.append(budget_match(results[base],results[aug],n,bidx,end))
        if not ablate:
            for u,w in [('basic','uses'),('uses','access'),('basic','access'),('access','prim'),
                  ('access','tag'),('access','mandate'),('access','target'),('access','receivable'),('access','internal'),
                  ('none',aug),('always',aug),('monitor',aug),('recent',aug),('put90',aug)]:
                con(u,w,u+'_to_'+w)
            # Workload calibration uses only the tuning sample, fixed threshold mixtures.
            if base in lock['mix'] and aug in lock['mix']:
                a1=combined(lock['mix'][base],sc[base],o);b1=combined(lock['mix'][aug],sc[aug],o)
                comparisons.append(contrast(a1,b1,n,bidx,end,'frozen_mix'))
            for _,c in choices[choices.endpoint==end].iterrows():
                a,_,_,_=decisions(sc[c.model]>=c.threshold,o)
                costs.append(dict(endpoint=end,ratio=c.cost,group=c.group,model=c.model,threshold=c.threshold,
                    reviews=a['alerts'].mean(),false=a['false'].mean(),missed=a['missed'].mean(),
                    loss=(a['burden']+c.cost*a['missed']).mean(),never=c.cost*a['events'].mean()))
            # PRIM overlap is computed on the same at-risk records, irrespective of tuned operating point.
            mask=o['valid']
            selected=(sc['prim']>0)&mask
            for i,rep in enumerate(fit['replicas']):
                alt=(prim_score(x,rep)>0)&mask
                stability.append(dict(endpoint=end,replica=i+1,reference=selected.sum(),other=alt.sum(),
                   jaccard=divide((selected&alt).sum(),(selected|alt).sum()),hits=(alt&o['truth']).sum(),
                   density=divide((alt&o['truth']).sum(),alt.sum()),coverage=divide((alt&o['truth']).sum(),o['truth'].sum())))
            old=np.zeros_like(mask)
            for j,box in enumerate(fit['prim']):
                mem=rule_mask(x,box['rule'])&mask&~old
                old=old|mem
                histories.append(dict(endpoint=end,box=j+1,members=mem.sum(),events=(mem&o['truth']).sum(),
                        distinct_parents=(mem.reshape(m,n,RCOUNT).any(axis=(0,2))).sum(),
                        precision=divide((mem&o['truth']).sum(),mem.sum()),
                        coverage=divide((mem&o['truth']).sum(),o['truth'].sum()),rule=json.dumps(box['rule'])))
        print(tag,end,base,aug,round(results[base]['loss'].mean(),4),round(results[aug]['loss'].mean(),4),flush=True)
    emit('performance',regs);emit('contrasts',comparisons);emit('by_policy',slices)
    emit('prim_stability',stability);emit('alternative_labels',sensitivity);emit('by_review',counts)
    emit('prim_boxes',histories);emit('cost_frontier',costs)
    if cases:table(output/(tag+'_path_loss.csv.gz'),pd.concat(cases,ignore_index=True))
    if alerts:table(output/(tag+'_openings.csv.gz'),pd.concat(alerts,ignore_index=True))
    if raw:
        # Public export excludes IDs as predictors and does not include future labels.
        ii,jj=np.where(y['live'])
        keys=dict(parent=ids[ii%n],rule=np.array([q.name for q in pols])[ii//n],review_day=DATES[jj])
        fields={k:x[k][ii,jj] for k in sorted(PUBLIC)}
        for end in ('sale','pay'):
            for k in ('basic','uses','access','prim'):
                fields[end+'_'+k]=scores_from_one(x,trained[end],k)[ii,jj]
        table(output/(tag+'_public.csv.gz'),pd.DataFrame({**keys,**fields}))
        table(output/(tag+'_labels.csv.gz'),pd.DataFrame({**keys,**{k:y[k][ii,jj] for k in ['sale','pay','lead','episode_lead','first_lead','observed','omission']}}))
def scores_from_one(x,fit,k):
    return prim_score(x,fit[k]) if k=='prim' else predict_linear(x,fit[k])
def audit(folder,report):
    ii=np.flatnonzero(parents()=='audit')
    x,y=load(folder,subset=ii)
    score_panel(x,y,branches(),ii,report,report,'audit',raw=True)
    del x,y
    for lag in (7,14):
        x,y=load(str(folder)+str(lag),subset=ii)
        score_panel(x,y,branches(),ii,report,report,'delay'+str(lag),ablate=True)
        del x,y
    x,y=load(folder,additional(),subset=ii)
    score_panel(x,y,additional(),ii,report,report,'diagnostic',ablate=True)
if __name__=='__main__':
    import sys
    audit(*sys.argv[1:])


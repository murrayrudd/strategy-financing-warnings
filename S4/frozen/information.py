"""Identical-history bounds and decision sensitivities on the development audit only."""
from evaluate import *
def history_groups(x,y,ids,extras):
    # Restrict comparisons to siblings on an identical market. Pairwise direct equality
    # on the entire available sequence is stricter than equality of a single score.
    m=len(branches());n=len(ids);d=RCOUNT
    val=lambda a:a.reshape(m,n,d)
    live=val(y['live']);data=np.zeros_like(live,dtype='int16')
    for i in range(m):
        data[i]=i
        for j in range(i):
            same=np.ones((n,d),bool)
            for k in sorted(PUBLIC|set(extras)):
                group=val(x[k])
                same&=group[i]==group[j]
            same=np.logical_and.accumulate(same,axis=1)
            data[i]=np.where(same,np.minimum(j,data[i]),data[i])
    rows=[]
    for e in ['sale','pay']:
        truth=val(y[e]);minimum=np.zeros((n,d),int);ambig=minimum.copy()
        for i in range(m):
            sel=live&(data==i)
            pos=(sel&truth).sum(axis=0);neg=(sel&~truth).sum(axis=0)
            minimum+=np.minimum(pos,neg)
            ambig+=(pos+neg)*((pos>0)&(neg>0))
        for j,t in enumerate(DATES):
            rows.append(dict(endpoint=e,extra=extras[0] if len(extras)==1 else 'all_extra' if extras else 'public',
                       date=mark_time(t),active=live[:,:,j].sum(),hits=truth[:,:,j].sum(),
                       ambiguous=ambig[:,j].sum(),minimum_mistakes=minimum[:,j].sum()))
    return rows
def compute(folder,report):
    ids=np.flatnonzero(parents()=='audit');n=len(ids)
    x,y=load(folder,subset=ids)
    out=Path(report)
    groups=pd.DataFrame([r for extra in [[],['tag'],['mandate'],['target'],['receivable'],DISC] for r in history_groups(x,y,ids,extra)])
    table(out/'history_bounds.csv',groups)
    totals=groups.groupby(['endpoint','extra'],as_index=False)[['active','hits','ambiguous','minimum_mistakes']].sum()
    table(out/'history_totals.csv',totals)
    models=readfile(report,'models')
    locks=readfile(report,'operating')
    # A pair that diverges only in settlement time. The final Friday more than 7d before the put is Sep 3.
    a,b=5,6
    assert branches()[a].name=='last_day' and branches()[b].name=='late_receipt'
    sa=slice(a*n,(a+1)*n);sb=slice(b*n,(b+1)*n)
    i=np.where(DATES==ix('2027-09-03'))[0][0]
    for k in PUBLIC:
        assert np.array_equal(x[k][sa,:i+1],x[k][sb,:i+1])
    info=pd.DataFrame(dict(parent=ids,access_score_sale=scores_from_one(x,models['sale'],'access')[sa,i],
        access_score_pay=scores_from_one(x,models['pay'],'access')[sa,i],
        t1_stopped=y['pay'][sa,i],t2_stopped=y['pay'][sb,i],t1_sale=y['sale'][sa,i],
        t2_sale=y['sale'][sb,i],t1_volume=y['observed'][sa,i],t2_volume=y['observed'][sb,i]))
    assert (info.t1_volume==info.t2_volume).all()
    table(out/'paired_settlement.csv',info)
    loss=pd.read_csv(out/'audit_path_loss.csv.gz')
    parents_df=pd.read_csv(out/'parents.csv').set_index('ids')
    res=[]
    for end in ['sale','pay']:
        frame=loss[loss.endpoint==end].pivot(index=['parent','branch'],columns='model',values='loss').reset_index()
        frame=frame.join(parents_df[['linked','length','depth']],on='parent')
        for key,weight in [('uniform',np.ones(len(frame))),('long_closures_2x',1+(frame.length>=270).astype(int)),
             ('long_closures_only',(frame.length>=270).astype(int)),('linked_only',frame.linked.astype(int)),
             ('independent_only',(~frame.linked).astype(int)),('deep_shock_only',(frame.depth>=.5).astype(int)),
             ('wait20_half',1-.5*(frame.branch=='wait20')),('without_retire',(frame.branch!='retire').astype(int))]:
            v=np.average(frame[['basic','uses','access']].to_numpy(),axis=0,weights=weight)
            res.append(dict(endpoint=end,scenario=key,parents=frame.parent[weight>0].nunique(),
                            basic=v[0],uses=v[1],access=v[2],difference=v[2]-v[0]))
    table(out/'weights.csv',pd.DataFrame(res))
    # Weekly PRIM coverage and stability of the deployed first boxes, in addition to the full union.
    res=[]
    for end in ['sale','pay']:
        selected=locks[end]['thresholds']['prim']
        ref=(prim_score(x,models[end]['prim'])>=selected)&y['live']
        for j,r in enumerate(models[end]['replicas']):
            member=(prim_score(x,r)>=selected)&y['live']
            res.append(dict(endpoint=end,case=j+1,threshold=selected,alerts=member.sum(),
                        jaccard=divide((ref&member).sum(),(ref|member).sum()),same_as_recency=np.array_equal(ref,(x['reported_sales28']>0)&y['live'])))
    table(out/'deployed_prim_stability.csv',pd.DataFrame(res))
    # Operating point fixed. Escalation costs remain 0.10 plus 0.15 for renewals.
    res=[]
    for e in ['sale','pay']:
        d=loss[loss.endpoint==e]
        for k in ['basic','uses','access','prim','monitor']:
            w=d[d.model==k]
            for ratio in [1,2,3,4,5,7.5,10,15,20]:
                res.append(dict(endpoint=e,model=k,cost=ratio,loss=(w.burden+ratio*w.missed).mean(),
                           no_alert=ratio*w.events.mean()))
    table(out/'fixed_cost.csv',pd.DataFrame(res))
if __name__=='__main__':
    import sys
    compute(*sys.argv[1:])


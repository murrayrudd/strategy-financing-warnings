"""Additional development checks prompted by the primary comparison. They cannot replace it."""
from evaluate import *
from sklearn.tree import DecisionTreeClassifier
SPLIT=POOL+['reported_cash','reported_reserve','floor','usable_excess']
NOAGE=[k for k in ACCESS if k!='stale']
def tree_fit(x,y,names,endpoint):
    take=y['live'];a=np.stack([x[k][take] for k in names],axis=1)
    r=DecisionTreeClassifier(criterion='entropy',max_depth=4,min_samples_leaf=.02,max_leaf_nodes=12,
                random_state=510168).fit(a,y[endpoint][take].astype(int))
    t=r.tree_
    return dict(variables=names,feature_index=t.feature.tolist(),split=t.threshold.tolist(),left=t.children_left.tolist(),
           right=t.children_right.tolist(),rate=t.value[:,0,1].tolist())
def tree_score(x,model):
    out=np.zeros(x['price'].shape,dtype='float32')
    def node(i,a):
        if model['left'][i]==-1:
            out[a]=model['rate'][i];return
        go=x[model['variables'][model['feature_index'][i]]].astype(float)<=model['split'][i]
        node(model['left'][i],a&go);node(model['right'][i],a&~go)
    node(0,np.ones_like(out,bool))
    return out
def check_scores(x,challenge,standard):
    return {**{k:(tree_score(x,m) if k.startswith('tree') else predict_linear(x,m)) for k,m in challenge.items()},
            **{k:predict_linear(x,standard[k]) for k in ('basic','access','uses')}}
def fit_extras(folder,report):
    checks={}
    x,y=load(folder,subset=np.flatnonzero(parents()=='fit'))
    for e in ['sale','pay']:
        checks[e]={'split':fit_linear(x,y[e],y['live'],SPLIT),'noage':fit_linear(x,y[e],y['live'],NOAGE)}
        for k,fields in [('tree_basic',POOL),('tree_access',ACCESS)]:
            checks[e][k]=tree_fit(x,y,fields,e)
            print(e,k,flush=True)
    del x,y
    std=readfile(report,'models');fixed=readfile(report,'operating')
    xp,yp=load(folder,subset=np.flatnonzero(parents()=='tune'))
    params={};grid=[]
    for e in ('sale','pay'):
        o=normalize(yp,e);params[e]={}
        for k,s in check_scores(xp,checks[e],std[e]).items():
            if k in fixed[e]['thresholds']:
                params[e][k]=fixed[e]['thresholds'][k];continue
            rows=[]
            for t in candidates(k,s,yp['live']):
                a,_,_,_=decisions(s>=t,o)
                rows.append(dict(endpoint=e,model=k,threshold=t,**compact(a)))
            grid.extend(rows)
            params[e][k]=float(choose(pd.DataFrame(rows)).threshold)
    table(Path(report)/'secondary_grid.csv',pd.DataFrame(grid))
    (Path(report)/'secondary.json').write_text(json.dumps(dict(checks=checks,params=params),indent=2,allow_nan=False)+'\n')
def evaluate_extras(folder,report):
    std=readfile(report,'models')
    r=readfile(report,'secondary')
    ids=np.flatnonzero(parents()=='audit');n=len(ids)
    x,y=load(folder,subset=ids)
    rows=[];comp=[];ablate=[]
    seed=boot_idx(n,512661)
    for lag in [0,7,14]:
        xn,yn=(x,y) if not lag else load(str(folder)+str(lag),subset=ids)
        for e in ['sale','pay']:
            ss=check_scores(xn,r['checks'][e],std[e])
            o=normalize(yn,e);preds={}
            if lag:
                ss['hold_age']=predict_linear(dict(xn,stale=x['stale']),std[e]['access'])
                ss['age_only']=predict_linear(dict(x,stale=xn['stale']),std[e]['access'])
            for k,s in ss.items():
                th=r['params'][e].get(k,r['params'][e]['access'])
                a,sel,lead,_=decisions(s>=th,o);preds[k]=a
                rows.append(dict(delay=lag,endpoint=e,model=k,**stats(a,sel,lead,o,e)))
            for a,b in [('basic','split'),('split','uses'),('split','access'),('basic','access'),('basic','noage'),
                         ('tree_basic','tree_access'),('tree_basic','access'),('access','tree_access')]:
                comp.append(dict(delay=lag,**contrast(preds[a],preds[b],n,seed,e,a+'_to_'+b)))
            if lag==0:
                a,b=preds['basic'],preds['access']
                for j,q in enumerate(branches()):
                    keep=(np.arange(len(a['events']))//n!=j)
                    aa={k:v[keep] for k,v in a.items()};bb={k:v[keep] for k,v in b.items()}
                    ablate.append(dict(removed=q.name,**contrast(aa,bb,n,seed,e,'omit')))
    table(Path(report)/'secondary_results.csv',pd.DataFrame(rows))
    table(Path(report)/'secondary_differences.csv',pd.DataFrame(comp))
    table(Path(report)/'leave_one_policy_out.csv',pd.DataFrame(ablate))
if __name__=='__main__':
    import sys
    fit_extras(*sys.argv[1:])
    evaluate_extras(*sys.argv[1:])


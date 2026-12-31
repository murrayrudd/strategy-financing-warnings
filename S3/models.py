"""Frozen candidate definitions, training transforms, regularized regressions and PRIM boxes."""
from generate import *
import warnings
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
PRICE=['price','drawdown','rtn30','run35','cum35','low30']
CAL=['days_to_put','due90','annual_entry','face90']
RECENT=['reported_sales28','sales7']
POOL=PRICE+CAL+RECENT+['gross_cash','runway','net28','pooled_gap']
USE=POOL+['reported_cash','reported_reserve','floor','usable_excess','hard_gap','service_gap','gap50','gap0','gap180','gap365','gap_coins','first_due','need_per_session']
ACCESS=USE+['pace_gap','slow_gap','too_late','strc_discount','mstr','net7','shares28','repurchase28','preferred28','security_lag','stale']
DISC=['tag','mandate','target','receivable']
PRIVATE=['internal_need','internal_authority','internal_pending','internal_cash']
SETS={'price':PRICE,'calendar':CAL,'basic':POOL,'uses':USE,'access':ACCESS,**{k:ACCESS+[k] for k in DISC},
      'internal':ACCESS+DISC+PRIVATE}
PUBLIC=set(ACCESS+['weekend_age','btc_disclosed'])
COMPARATORS=['monitor','long_monitor','put90','recent','price','calendar','basic']
NEW=['uses','access','prim']
FIXED=['none','all','monitor','long_monitor','put90','recent','unfunded']
def fixed_scores(x):
    return dict(none=x['price']<0,all=x['price']>=0,monitor=x['run35']>=30,long_monitor=x['cum35']>=270,
            put90=x['due90']>0,recent=x['reported_sales28']>0,unfunded=x['hard_gap']>0)
def transform(k,x):
    if k in ('price','mstr'):return np.log(np.maximum(x,0.01))
    if k in ('rtn30','drawdown','due90','mandate','internal_authority','strc_discount','security_lag','stale'):return x
    if k in ('reported_sales28','sales7','gap_coins','shares28'):return np.log1p(10*pos(x))
    return np.log1p(pos(x))
def fit_linear(x,target,mask,names):
    z=np.column_stack([transform(k,x[k][mask]) for k in names]).astype('float64')
    mean=z.mean(axis=0);sd=z.std(axis=0);sd[sd<1e-7]=1
    z-=mean;z/=sd
    with warnings.catch_warnings():
        warnings.simplefilter('error',ConvergenceWarning)
        r=LogisticRegression(C=.10,solver='newton-cholesky',max_iter=80,tol=1e-6).fit(z,target[mask])
    return dict(features=names,mean=mean.tolist(),sd=sd.tolist(),coeff=r.coef_[0].tolist(),
        intercept=r.intercept_[0].item(),iterations=int(r.n_iter_[0]),n=len(z))
def predict_linear(x,m):
    s=np.full(x['price'].shape,m['intercept'],float)
    for k,mu,sd,coef in zip(m['features'],m['mean'],m['sd'],m['coeff']):
        s+=(transform(k,x[k]).astype(float)-mu)*(coef/sd)
    return expit(s).astype('float32')
def rule_mask(x,rule):
    sel=np.ones_like(x['price'],dtype=bool)
    for key,(lo,hi) in rule.items():
        if lo is not None:sel&=x[key]>=lo
        if hi is not None:sel&=x[key]<=hi
    return sel
def prim_score(x,boxes):
    # Ordinal union score. The most concentrated training box has the highest score.
    y=np.zeros_like(x['price'],dtype='float32')
    for b in boxes:y=np.maximum(y,rule_mask(x,b['rule'])*np.float32(b['density']))
    return y
def prim(x,y,mask,seed=77103):
    """PRIM. Discretize training predictors on an empirical grid, peel both tails,
    permit no more than four dimensions, paste to recover coverage and cover sequentially.
    Largest density gain per removed observation wins a peel. Path choice uses F1.
    Quantile approximation affects discovery only. Exported limits are in original units.
    """
    rng=np.random.default_rng(seed)
    ii=np.flatnonzero(mask)
    if len(ii)>140000:ii=np.sort(rng.choice(ii,140000,replace=False))
    truth=y.ravel()[ii].astype('int8')
    names=list(dict.fromkeys(ACCESS))
    values=[];groups=[]
    for k in names:
        t=x[k].ravel()[ii]
        # Equal-frequency cuts augmented by zero and the extremes.
        vals=np.unique(np.r_[np.quantile(t,np.arange(1,41)/40,method='higher'),t.min(),t.max(),0. if t.min()==0 else t.min()])
        # Bin according to the next higher endpoint. Store observed bin minima/maxima.
        group=np.searchsorted(vals,t,side='left')
        lower=np.full(len(vals),np.inf);upper=-lower
        np.minimum.at(lower,group,t);np.maximum.at(upper,group,t)
        groups.append(group.astype('uint8'));values.append((lower,upper))
    grp=np.vstack(groups)
    rem=np.ones(len(ii),bool)
    output=[];minimum_count=int(np.ceil(.025*len(ii)))
    def metric(a):
        v=truth[a].sum()
        return 2*v/(a.size+total) if total else 0.
    for u in range(3):
        total=truth[rem].sum()
        if total<25:break
        rows=np.flatnonzero(rem)
        baseline=total/len(rows)
        low=np.zeros(len(names),int);high=np.array([len(g[0])-1 for g in values])
        dims=set();best=None
        for iteration in range(32):
            size=len(rows)
            if size<=minimum_count:break
            hit=truth[rows];cnt=hit.sum()
            pick=None
            for j in range(len(names)):
                if len(dims)>=4 and j not in dims:continue
                v=grp[j,rows]
                n=len(values[j][0])
                hist=np.bincount(v,minlength=n)
                yes=np.bincount(v,weights=hit,minlength=n)
                for side in (0,1):
                    nums=hist[::-1] if side else hist
                    cuts=nums.cumsum()
                    valid=np.flatnonzero((nums>0)&(cuts>0)&(size-cuts>=minimum_count))
                    if not len(valid):continue
                    # Drop a tail closest to 10%. Tied values cannot be split.
                    b=valid[np.argmin(np.abs(cuts[valid]/size-.10))]
                    gone=int(cuts[b])
                    if gone>.95*size:continue
                    rest=size-gone
                    rate=(cnt-(yes[::-1] if side else yes)[:b+1].sum())/rest
                    gain=(rate-cnt/size)/gone
                    key=(gain,rate,-gone)
                    if gain>1e-14 and (pick is None or key>pick[0]):pick=(key,j,side,b)
            if pick is None:break
            _,j,side,b=pick
            if side:high[j]=len(values[j][0])-2-b
            else:low[j]=b+1
            dims.add(j)
            rows=rows[(grp[j,rows]>=low[j])&(grp[j,rows]<=high[j])]
            score=metric(rows)
            if best is None or score>best[0]:
                best=(score,low.copy(),high.copy(),set(dims),len(rows))
        if best is None:break
        qual,low,high,dims,num=best
        # Paste one adjacent bin at a time where F1 improves, maintaining excess density.
        allrem=np.flatnonzero(rem)
        def select(l,h):
            ok=rem.copy()
            for j in sorted(dims):ok&=(grp[j]>=l[j])&(grp[j]<=h[j])
            return np.flatnonzero(ok)
        rows=select(low,high)
        for _ in range(12):
            move=None
            for j in sorted(dims):
                for side in (0,1):
                    l=low.copy();h=high.copy()
                    if side:h[j]+=1
                    else:l[j]-=1
                    if l[j]<0 or h[j]>=len(values[j][0]):continue
                    new=select(l,h)
                    score=metric(new)
                    if score>qual+1e-10 and truth[new].mean()>baseline and (move is None or score>move[0]):
                        move=(score,l,h,new)
            if move is None:break
            qual,low,high,rows=move
        rule={}
        for j in sorted(dims):
            # Bounds include the first actual value in the lower bin and last in the upper bin.
            a=float(values[j][0][low[j]]) if low[j] else None
            b=float(values[j][1][high[j]]) if high[j]!=len(values[j][0])-1 else None
            if a is not None or b is not None:rule[names[j]]=(a,b)
        if not rule or truth[rows].mean()<=baseline:break
        output.append(dict(rule=rule,density=float(truth[rows].mean()),mass=len(rows)/len(ii),
              count=len(rows),events=int(truth[rows].sum()),fit_sample=len(ii),coverage=float(truth[rows].sum()/truth.sum())))
        rem[rows]=False
    return output
def fit_models(x,y):
    trained={}
    parent=np.tile(np.flatnonzero(parents()=='fit'),len(branches()))
    for endpoint in ['sale','pay']:
        output={};start=time.time()
        for alg,fields in SETS.items():
            output[alg]=fit_linear(x,y[endpoint],y['live'],fields)
            print(endpoint,alg,output[alg]['iterations'],round(time.time()-start,1),flush=True)
        output['prim']=prim(x,y[endpoint],y['live'])
        output['replicas']=[]
        for i in range(5):
            m=y['live']&(parent[:,None]%5!=i)
            output['replicas'].append(prim(x,y[endpoint],m,seed=77200+i))
        print(endpoint,'PRIM',output['prim'],round(time.time()-start,1),flush=True)
        trained[endpoint]=output
    return trained
def scores(x,trained):
    return {**fixed_scores(x),**{k:predict_linear(x,trained[k]) for k in SETS},'prim':prim_score(x,trained['prim'])}
def fit_all(folder,report):
    x,y=load(folder,subset=np.flatnonzero(parents()=='fit'))
    trained=fit_models(x,y)
    Path(report,'models.json').write_text(json.dumps(trained,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':
    import sys
    fit_all(*sys.argv[1:])


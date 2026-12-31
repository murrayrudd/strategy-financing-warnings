"""Prospective warning schedule and two distinct event clocks."""
from models import *
CAP=3
BUDGET=1.50
RATIO=5.
MINLEAD=7
NEXT=np.searchsorted(DATES,DATES+90,side='right')
def divide(a,b):
    return a/b if b else np.nan
def normalize(y,endpoint):
    stop=y['stop']
    if endpoint=='pay':
        el=stop[:,None]-DATES
        el=np.where((el>0)&(el<=90),el,0).astype('int16')
        events=(stop>0).astype('int16')
        first=el
        unsold=np.ones_like(el,float)
        early=(stop>0)&(stop<7)
    else:
        el=y['episode_lead'];events=(y['evt']>0).sum(axis=1)
        first=y['first_lead'];unsold=y['unsold']
        early=((y['evt']>0)&(y['evt']<7)).sum(axis=1)
    return dict(events=events,el=el,early=early,first=first,unsold=unsold,
                comp=y['pay']&~y['sale'] if endpoint=='sale' else np.zeros_like(y['pay']),
                valid=y['live'],truth=y[endpoint])
def activate(signal,cap=CAP):
    # Non-overlapping 90-day investigations. An alert is held open even if the score falls.
    # The next positive review after expiry is a renewal only if consecutive reviews straddle expiry.
    n,k=signal.shape
    assert k==RCOUNT
    guide=np.empty((n,k+1),np.int16)
    guide[:,-1]=k
    guide[:,:k]=np.minimum.accumulate(np.where(signal,np.arange(k,dtype='int16'),k)[:,::-1],axis=1)[:,::-1]
    rows=np.arange(n)
    next_idx=np.r_[NEXT,k]
    first=guide[:,0]
    cols=[];ren=[]
    for i in range(cap):
        cols.append(first)
        if i==0:ren.append(np.zeros(n,bool))
        else:ren.append((first<k)&(first==after)&signal[rows,np.maximum(first-1,0)])
        after=next_idx[first]
        first=guide[rows,after]
    return np.stack(cols,axis=1),np.stack(ren,axis=1)
def decisions(signal,o,cap=CAP):
    sel=signal&o['valid']
    dates,renew=activate(sel,cap)
    idx=np.minimum(dates,RCOUNT-1)
    rows=np.arange(len(idx))[:,None]
    marked=dates<RCOUNT
    el=o['el'][rows,idx]*marked
    matches=el>0
    good=el>=MINLEAD
    wrong=marked&~matches
    hyp=wrong&o['comp'][rows,idx]
    count=lambda x:x.sum(axis=1)
    first=good&(o['first'][rows,idx]>0)
    stats=dict(events=o['events'],unreachable=o['early'].astype(int),
          timely=count(good),lead1=count(matches),lead30=count(el>=30),
          late=count(matches&~good),false=count(wrong),alerts=count(marked),renew=count(renew),
          uncertain=count(hyp),before_first=count(first),fraction_left=(o['unsold'][rows,idx]*good).sum(axis=1))
    stats['missed']=stats['events']-stats['timely']
    stats['burden']=stats['false']+.10*stats['alerts']+.15*stats['renew']
    stats['loss']=stats['burden']+RATIO*stats['missed']
    assert stats['missed'].min()>=0
    return stats,sel,el,dates
def compact(a):
    n=len(a['events'])
    return {k:v.sum()/n for k,v in a.items() if k in ['loss','alerts','burden','timely','events','missed','false','uncertain','late','renew']}
def stats(a,sel,lead,o,endpoint,sub=None):
    if sub is not None:
        a={k:v[sub] for k,v in a.items()}
        o={k:v[sub] for k,v in o.items()}
        sel=sel[sub];lead=lead[sub]
    n=len(sel);s={k:v.sum() for k,v in a.items()}
    obs=o['valid'].sum()
    true=o['truth'].sum()
    triggers=sel.sum()
    hits=(sel&o['truth']).sum()
    rate=divide(true,obs);ppv=divide(hits,triggers)
    t=lead[lead>=MINLEAD]
    med=np.median(t) if t.size else np.nan
    return dict(paths=n,windows=obs,positive_windows=true,signals=triggers,positive_signals=hits,
       event_rate=rate,signal_precision=ppv,signal_recall=divide(hits,true),lift=divide(ppv,rate),
       competing=o['comp'].sum(),flagged_competing=(sel&o['comp']).sum(),
       alerts_per_path=s['alerts']/n,episode_recall=divide(s['timely'],s['events']),
       alert_precision=divide(s['timely'],s['alerts']),median_lead=med,
       prior_to_first_share=divide(s['before_first'],s['timely']) if endpoint=='sale' else np.nan,
       avg_fraction_left=divide(s['fraction_left'],s['timely']) if endpoint=='sale' else np.nan,
       loss_per_path=s['loss']/n,lower_loss=(s['loss']-s['uncertain'])/n,
       **{k:v for k,v in s.items() if k not in ['loss','fraction_left']})
def candidates(name,s,live):
    if name in FIXED:return [.5]
    a=s[live]
    qs=np.unique(np.r_[np.arange(0.,1.001,.025),.005,.01,.99,.995,.999])
    return np.unique(np.r_[-1.,np.quantile(a,qs,method='higher'),1.1]).tolist()
def choose(frame,cost=RATIO,budget=BUDGET):
    ok=frame[frame.alerts<=budget+1e-9].copy()
    ok['risk']=ok.burden+cost*ok.missed
    return ok.sort_values(['risk','alerts','model','threshold'],ascending=[True,True,True,False]).iloc[0]
def capmix(frame,budget=BUDGET):
    # Two fixed score thresholds chosen on calibration only. A coin independent of outcomes
    # assigns an entire case to one of them. Report expected costs algebraically.
    best=None
    for i,r in frame[frame.alerts<=budget+1e-8].iterrows():
        for j,s in frame[frame.alerts>=budget-1e-8].iterrows():
            if s.alerts-r.alerts<1e-9:w=1.
            else:w=(s.alerts-budget)/(s.alerts-r.alerts)
            loss=w*r.loss+(1-w)*s.loss
            if best is None or loss<best['expected']:
                best=dict(lo=float(r.threshold),hi=float(s.threshold),weight=float(w),expected=float(loss))
    return best
def tune_models(x,y,trained,report):
    lock={};rows=[];front=[]
    for end in ['sale','pay']:
        sc=scores(x,trained[end]);o=normalize(y,end)
        for k,v in sc.items():
            for t in candidates(k,v,y['live']):
                a,_,_,_=decisions(v>=t,o)
                rows.append(dict(endpoint=end,model=k,threshold=t,**compact(a)))
        data=pd.DataFrame([r for r in rows if r['endpoint']==end])
        thresholds={};mixtures={}
        for k in sc:
            part=data[data.model==k]
            thresholds[k]=float(choose(part).threshold) if k not in FIXED else .5
            if k not in FIXED:mixtures[k]=capmix(part)
        simple=choose(data[data.model.isin(COMPARATORS)])
        public=choose(data[data.model.isin(NEW)])
        for cost in [1,2,3,4,5,7.5,10,15,20]:
            for group,names in [('benchmark',COMPARATORS),('augmented',NEW)]:
                f=choose(data[data.model.isin(names)],cost=cost)
                front.append(dict(endpoint=end,cost=cost,group=group,model=f.model,threshold=f.threshold,
                   risk=f.risk,alerts=f.alerts))
        lock[end]=dict(baseline=simple.model,augmented=public.model,thresholds=thresholds,mix=mixtures)
        print(end,'selected',simple.model,simple.threshold,simple.risk,public.model,public.threshold,public.risk,flush=True)
    table(Path(report)/'tuning_grid.csv',pd.DataFrame(rows))
    table(Path(report)/'cost_choices.csv',pd.DataFrame(front))
    Path(report,'operating.json').write_text(json.dumps(lock,indent=2,allow_nan=False)+'\n')
    return lock

def resample(y,idx):
    return {k:v[idx] for k,v in y.items()}
def readfile(folder,name):return json.loads(Path(folder,name+'.json').read_text())
if __name__=='__main__':
    import sys
    folder,report=sys.argv[1:]
    x,y=load(folder,subset=np.flatnonzero(parents()=='tune'))
    tune_models(x,y,readfile(report,'models'),report)


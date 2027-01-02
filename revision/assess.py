"""Resample whole paired markets within replications. Preserve differences in realized workload."""
from study import *
from functools import lru_cache
from itertools import combinations
OUT=Path(sys.argv[1])
metrics=[];contrasts=[];regrets=[];onset=[]
def rat(a,b):
    return a/b if b else np.nan
@lru_cache(maxsize=2)
def random_weights(f):
    w=[]
    for i in range(1,4):
        spec=inputs(f,i);n=spec['n']
        rg=np.random.default_rng(spec['bootstrap_seed'])
        w.append(np.vstack([np.ones(n),rg.multinomial(n,np.full(n,1./n),size=2000)])/n)
    return np.stack(w)
def resample(W,v):
    # v = replication x market x dimension
    return W@v
def add(info,what,d):
    value=d.mean(axis=0)
    l,h=np.quantile(value[1:],[.025,.975])
    contrasts.append(dict(**info,contrast=what,estimate=value[0],lo=l,hi=h,r1=d[0,0],r2=d[1,0],r3=d[2,0]))
def evaluate(count,labels,keys,pol,info):
    # count = replication x policy x score x market x counts
    W=random_weights(info['family'])
    n=count.shape[0]*count.shape[1]*count.shape[3]
    assert count.shape[0]==3 and count.shape[-1]==len(FIELDS)
    assert (abs(count[:,:,:,:,2]-count[:,:,:,:,1]-count[:,:,:,:,3]-count[:,:,:,:,4])<1e-7).all()
    sets={}
    for j,key in enumerate(keys):
        ep,mod,cap=key.split('_')
        c=count[:,:,j]
        s=c.sum(axis=(0,1,2))
        E,H,O,U,L,N,T,P,lead,before=s
        events=c[...,0]
        if ep=='pay':assert np.array_equal(events>0,labels[...,3]>0)
        if ep=='first':assert np.array_equal(events>0,labels[...,0]>0)
        if ep=='cross':assert np.max(abs(events-labels[...,2]))<1.e-8
        assert np.all(c[...,1]<=events+1e-8)
        sets.setdefault((ep,cap.replace('random','')),[]).append(j)
        base=dict(**info,endpoint=ep,model=mod,budget=cap)
        loss=(U+.1*O+.15*N+5*(E-H))/n
        metrics.append(dict(**base,cases=n,events=E,hits=H,openings=O,unmatched=U,late=L,renewals=N,
            opens=O/n,coverage=100*rat(H,E),precision=100*rat(H,O),avg_lead=rat(lead,H),
            loss=loss,none=5*E/n,put_stops=P,put_hits=T if ep=='pay' else np.nan,
            precede=before if ep=='cross' else np.nan))
        if ep=='first':
            f,k,v,stop=np.moveaxis(labels,-1,0)
            hit=c[...,1]
            assert np.all(hit[f<7]==0)
            for name,mask in dict(all=f>0,principal=k==1,reserve=k==2,repurchase=k==3,
                           no_cross=(f>0)&(v==0),has_cross=(f>0)&(v>0)).items():
                events=mask.sum();can=(mask&(f>=7)).sum()
                onset.append(dict(**base,purpose=name,sales=events,eligible=can,hits=hit[mask].sum(),
                              coverage=100*rat(hit[mask].sum(),events),eligible_pct=100*rat(hit[mask].sum(),can),
                              median_day=np.median(f[mask]) if events else np.nan))
    # Average across policies before deciding which rule in a market has the smallest loss.
    a=count.mean(axis=1).transpose(0,2,1,3)
    aa=resample(W,a[...,:6].reshape(3,a.shape[1],-1)).reshape(3,2001,len(keys),6)
    for (ep,cap),ix in sets.items():
        names=['random' if 'random' in keys[j] else keys[j].split('_')[1] for j in ix]
        opens=aa[:,:,ix,2]
        def name(i):return names.index(i)
        for mult in (2,5,10):
            meta=dict(**info,endpoint=ep,budget=cap,cost=mult)
            event,hits,op,u,late,renew=np.moveaxis(aa[:,:,ix,:],-1,0)
            loss=mult*(event-hits)+u+.1*op+.15*renew
            zero=mult*event
            for i,item in enumerate(names):
                add(meta,item+'-none',loss[:,:,i]-zero[:,:,i])
            pairs=[]
            if ep=='pay':
                pairs=[('payD','payC'),('payD','payB'),('payD','payA'),('payC','payA'),('payB','payA')]
                if 'faceD' in names:pairs.extend([('faceD','payD'),('paceD','payD')])
                if 'random' in names:pairs.extend([(a,'random') for a in ('payD','faceD','paceD')])
                fx=loss[:,:,name('payD')]-loss[:,:,name('payC')]-loss[:,:,name('payB')]+loss[:,:,name('payA')]
                add(meta,'interaction',fx)
            else:pairs=[(ep+'D',ep+'C'),(ep+'D','volumeD'),(ep+'C','volumeC'),('volumeD','volumeC')]
            for a1,b1 in pairs:
                i,j=name(a1),name(b1)
                add(meta,a1+'-'+b1,loss[:,:,i]-loss[:,:,j])
                co=np.minimum(op[:,:,i],op[:,:,j])
                def same(k):
                    u=np.divide(co,op[:,:,k],out=np.zeros_like(co),where=op[:,:,k]>0)
                    return zero[:,:,k]+(loss[:,:,k]-zero[:,:,k])*u
                add(meta,'equal_'+a1+'-'+b1,same(i)-same(j))
            actual=a[:,:,ix,:]
            loss0=mult*(actual[...,0]-actual[...,1])+actual[...,3]+.1*actual[...,2]+.15*actual[...,5]
            assert np.allclose(loss0.mean(1),loss[:,0,:])
            use=list(range(len(names)))
            if ep=='pay' and cap=='free':use=[name('pay'+s) for s in 'ABCD']
            avail=np.concatenate([loss0[:,:,use],mult*actual[:,:,:1,0]],axis=2)
            regret=avail-avail.min(axis=-1,keepdims=True)
            for j,k in enumerate([names[i] for i in use]+['none']):
                v=regret[:,:,j].ravel()
                regrets.append(dict(**meta,model=k,mean=v.mean(),p95=np.quantile(v,.95),maximum=v.max(),zero=np.mean(v<1e-10)))
def blocks(f,o,t,x):
    counts=[];labels=[]
    for r in range(1,4):
        with np.load(OUT/'blocks'/f'{f}_{r}_{o}_{t}_{x}.npz') as z:
            assert list(z['fields'])==FIELDS
            if r==1:keys=list(z['names']);pol=list(z['policies']);lags=list(z['lags'])
            else:assert keys==list(z['names']) and pol==list(z['policies'])
            counts.append(z['counts']);labels.append(z['labels'])
    counts=np.stack(counts);labels=np.stack(labels)
    for j,lag in enumerate(lags):
        info=dict(family=f,opening=o,tender=t,sample=x,delay=lag)
        v=counts[:,:,j];q=labels[:,:,j]
        if x=='wait':
            for i,k in enumerate(pol):evaluate(v[:,i:i+1],q[:,i:i+1],keys,[k],dict(info,sample=k))
        else:
            evaluate(v,q,keys,pol,info)
            if x=='draw' and 'wait20' in pol:
                sel=[i for i,k in enumerate(pol) if k!='wait20']
                evaluate(v[:,sel],q[:,sel],keys,[pol[i] for i in sel],dict(info,sample='omit20'))
                if lag==0 and f=='ordinary':
                    i=pol.index('wait20')
                    evaluate(v[:,i:i+1],q[:,i:i+1],keys,['wait20'],dict(info,sample='wait20'))
if __name__=='__main__':
    check()
    for f,r,o,t,x in grid():
        if r==1:blocks(f,o,t,x)
    for rows,file in [(metrics,'performance'),(contrasts,'comparisons'),(regrets,'regret'),(onset,'first_sales')]:
        pd.DataFrame(rows).to_csv(OUT/(file+'.csv'),index=False,float_format='%.10g')
        print(file,len(rows))

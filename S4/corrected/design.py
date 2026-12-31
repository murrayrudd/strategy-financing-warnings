"""Development only. No test seed is used in this module."""
from engine import *
SEED=31626041
DATES=np.array([d for d in REVIEWS if d+90<=T])
assert len(DATES)==92 and DATES[-1]+90==T and W-DATES[-1]==7
RCOUNT=len(DATES)
def branches():
    b=Rule('near',actual=-1)
    def arm(name,**kw):return replace(b,name=name,**kw)
    return [b,arm('late',forecast=.75),arm('year',look=365),arm('ramp',look=365,gradual=True,forecast=.75),
        arm('release',board='transfer',delay=5),arm('last_day',board='btc',delay=4),
        arm('late_receipt',board='btc',delay=4,coin=2),
        arm('paced',look=365,gradual=True,board='btc',lead=-1,forecast=.75),
        arm('wait20',look=365,wait=20,board='btc',lead=-1,forecast=1.),
        arm('restore',refill=True),arm('retire',repurchase='btc'),
        arm('dual',channel='dual',equity=3,dated_debt=True)]
# Separate diagnostics receive zero fitting weight.
def additional():
    return [Rule('pooled',pooled=True,actual=-1),Rule('restricted_bridge',actual=-1,dated_debt=True),
            Rule('no_access',actual=-1,access='closed'),Rule('full',actual=1.)]

def market(n,seed=SEED):
    """Calendar-day Gaussian innovations with heterogeneous trend, shock and market closures."""
    rng=np.random.default_rng(seed)
    u=lambda l,h:rng.uniform(l,h,n)
    d=np.arange(T+1)[:,None]
    trend=u(-.42,.48)
    vol=u(.25,.78)
    def walk():
        a=rng.normal(size=(T+1,n))
        a[0]=0
        return np.cumsum(a,axis=0)/np.sqrt(365)
    shock_at=rng.integers(15,580,n)
    decline=rng.integers(30,100,n)
    recovery=rng.integers(80,510,n)
    depth=u(.12,.68)
    pulse=np.minimum(np.clip((d-shock_at)/decline,0,1),np.clip((shock_at+decline+recovery-d)/recovery,0,1))
    b=BTC*np.exp(trend*d/365+vol*walk()+np.log1p(-depth)*pulse)
    dd=1-b/np.maximum.accumulate(b,axis=0)
    linked=rng.random(n)<.5
    s=MSTR*(b/BTC)*np.exp(.18*walk()-.45*dd*linked)
    pref=np.clip(STRC+9*walk()+u(-3,12)*d/365-13*dd*linked,30,145)
    def channel():
        cap=u(.05,1.25)
        start=rng.integers(1,600,n)
        length=rng.integers(0,395,n)
        cutoff=u(.28,.68)
        closed=((d>=start)&(d<start+length)) | ((dd>cutoff)&linked)
        return cap,start,length,cutoff,np.where(closed,0,cap*np.maximum(.1,1-1.2*dd*linked))
    cap,start,length,cut,k=channel()
    cp,sp,lp,cutp,kp=channel()
    tenders=rng.choice([0.,.5,1.],size=(4,n),p=[.20,.30,.50])
    return dict(ids=np.arange(n),b=b,s=s,p=pref,k=k,kp=kp,cap=cap,actual=tenders[0],tenders=tenders,
        linked=linked,trend=trend,vol=vol,start=start,length=length,cut=cut,cp=cp,sp=sp,lp=lp,cutp=cutp,
        depth=depth,shock_at=shock_at,recovery=recovery,decline=decline)
def parents(n=2000):
    assert n==2000
    v=np.random.default_rng(31626042).permutation(n)
    return np.repeat(np.array(['fit','tune','audit']),[1200,400,400])[v]


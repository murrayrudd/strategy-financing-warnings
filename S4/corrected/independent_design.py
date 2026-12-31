"""Locked design for the next stage. Importing this file does not draw any path.
Do not include independent() or execute() in the development rerun.
"""
from primary import *
import tempfile
FAMILIES=['ordinary','cascade','dislocated','governance','regime','contingent']
def register():
    return [dict(family=family,replicate=j+1,n=1000 if i==0 else 500,
           seed=82341000+100*i+j+1,auxiliary_seed=91321000+100*i+j+1,
           bootstrap_seed=62481000+100*i+j+1)
           for i,family in enumerate(FAMILIES) for j in range(3)]
def independent(spec):
    family=spec['family'];n=spec['n']
    p=market(n,spec['seed'])
    rng=np.random.default_rng(spec['auxiliary_seed'])
    d=np.arange(T+1)[:,None]
    rules=branches()
    if family=='cascade':
        a=rng.integers(45,500,n);width=rng.integers(2,11,n)
        depth=rng.uniform(.5,.8,n)
        m=1-depth*np.clip((d-a)/width,0,1)*np.clip(1-(d-a-width)/630,0,1)
        p['b']*=m;p['s']*=m**1.4
        locked=(d>=a+width)&(d<a+width+150)
        for k in ['k','kp']:p[k][locked]=0.
    elif family=='dislocated':
        a=rng.choice([PUT,U,V,W],n)-rng.integers(40,95,n)
        m=1-.50*np.clip((d-a)/7,0,1)*np.clip(1-(d-a-7)/21,0,1)
        p['b']*=m;p['s']*=m
        # Normalized price recovery after 28 days. Capacity remains impaired independently.
        p['k'][(d>=a)&(d<a+150)]=0.
        p['kp'][(d>=a+12)&(d<a+100)]=0.
    elif family=='governance':
        # Funding and price drawdowns decouple. Conditional permission has extra delay.
        p['k']=p['cap']*np.where((d>=p['start'])&(d<p['start']+p['length']),0.,1.)
        p['kp']=p['cp']*np.where((d>=p['sp'])&(d<p['sp']+p['lp']),0.,1.)
        rules=[replace(q,delay=q.delay+2 if q.board!='none' and q.lead!=-1 else q.delay,
             coin=max(q.coin,3),equity=max(q.equity,3),rate=16) for q in rules]
        # The higher rate starts in February in the simulation. The public forecast
        # stays at 12 percent and can only see effects through subsequent reports.
    elif family=='regime':
        # New price family. Exogenous regimes with jumps and mean-reverting common residual.
        b=np.empty_like(p['b']);s=np.empty_like(p['s']);pref=np.empty_like(p['p'])
        b[0]=BTC;s[0]=MSTR;pref[0]=STRC
        bad=np.zeros(n,bool);error=np.zeros(n)
        for t in range(1,T+1):
            u=rng.random(n);bad=np.where(bad,u>.055,u<.018)
            jump=(rng.random(n)<np.where(bad,.018,.001))*rng.uniform(-.16,-.04,n)
            ret=np.where(bad,-.004,.0011)+np.where(bad,.043,.018)*rng.normal(size=n)+jump
            b[t]=b[t-1]*np.exp(ret)
            error=.975*error+.022*rng.normal(size=n)
            s[t]=MSTR*(b[t]/BTC)**1.35*np.exp(error)
            pref[t]=np.maximum(30,94+.975*(pref[t-1]-94)-.35*bad+1.2*rng.normal(size=n))
        p.update(b=b,s=s,p=pref)
        dd=1-b/np.maximum.accumulate(b,axis=0)
        for k,field in [('k',''),('kp','p')]:
            st=p['start' if k=='k' else 'sp'];dur=p['length' if k=='k' else 'lp']
            c=p['cap' if k=='k' else 'cp'];cut=p['cut'+field]
            p[k]=c*np.maximum(.1,1-1.2*dd*p['linked'])*~(((d>=st)&(d<st+dur))|((dd>cut)&p['linked']))
    elif family=='contingent':
        # Entirely held-out management rule. Once recent access has been weak, start early.
        # Otherwise leave funding until 42 calendar days before the next principal decision.
        rules=[Rule('contingent',look=180,gradual=True,forecast=.8,actual=-1,
                      board='btc',lead=10,delay=4,coin=3,channel='dual',avoid_late=True)]
        gate=np.zeros_like(p['k'],dtype=bool)
        weak=np.zeros(n,bool);last=0
        for t in range(1,T+1):
            due=next(a for a in DAYS if a>t)
            if due!=last:weak[:]=False;last=due
            idx=[v for v in range(max(1,t-35),t+1) if opens[v]][-20:]
            if len(idx)==20 and due-t<=180:
                weak|=(p['k'][idx]<.15).sum(axis=0)>=5
            gate[t]=weak|(due-t<=42)
        p['financing_gate']=gate
    else:assert family=='ordinary'
    return p,rules
def verify_lock():
    import hashlib
    for rec in (ROOT/'LOCK.sha256').read_text().splitlines():
        checksum,relative=rec.split('  ',1)
        if hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()!=checksum:
            raise ValueError('Changed protocol input '+relative)
    if json.loads((ROOT/'seeds.json').read_text())!=register():
        raise ValueError('Block registry differs from frozen design')
def execute(spec,output):
    """Explicit Step 4 entry point for one registered block, with isolated output."""
    verify_lock()
    if spec not in register():raise ValueError('Unknown block')
    output=Path(output).resolve()
    if output==ROOT/'results':raise ValueError('Preserve the development package')
    name=spec['family']+'_'+str(spec['replicate'])
    output.mkdir(exist_ok=True,parents=True)
    if any(output.glob(name+'_*.csv*')):raise FileExistsError('Keep earlier results for '+name)
    with tempfile.TemporaryDirectory() as tmp:
        p,rules=independent(spec)
        prep(tmp,p,rules,account_path=output/(name+'_financial.csv.gz'))
        x,y=load(tmp,rules)
        ids=p['ids']
        primary(x,y,rules,ids,ROOT/'results',output,name,spec['bootstrap_seed'])
        score_panel(x,y,rules,ids,ROOT/'results',output,name+'_secondary',spec['bootstrap_seed'])
        # Direct comparison of both locked models on the alternative outcome labels.
        robustness(x,y,output,name)
        from addenda import summarize
        summarize(x,y,output,name)
        for lag in [7,14]:
            prep(tmp,p,rules,lag=lag)
            x,y=load(tmp,rules)
            primary(x,y,rules,ids,ROOT/'results',output,name+'_lag'+str(lag),spec['bootstrap_seed'])
def robustness(x,y,output,name):
    fit=readfile(ROOT/'results','models')
    op=readfile(ROOT/'results','operating')
    rows=[]
    for e in ['sale','pay']:
        truth=[e,e+'180',e+'365']+(['low05','high2','high5','fixed'] if e=='sale' else [])
        for k in ['basic','uses','access']:
            signal=predict_linear(x,fit[e][k])>=op[e]['thresholds'][k]
            for l in truth:
                ok=y['eligible'+l[-3:]] if l.endswith(('180','365')) else y['live']
                rows.append(dict(endpoint=e,model=k,definition=l,windows=ok.sum(),events=(ok&y[l]).sum(),
                    flagged=(ok&signal).sum(),caught=(ok&signal&y[l]).sum()))
    table(Path(output)/(name+'_robustness.csv'),pd.DataFrame(rows))


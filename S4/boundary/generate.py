"""Prepare one development panel. Each output folder belongs to a single sample."""
from panel import *
from pathlib import Path
import pandas as pd, argparse, time, gc
def table(path,df):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    kw={'compression':dict(method='gzip',mtime=0,compresslevel=3)} if path.suffix=='.gz' else {}
    df.to_csv(path,index=False,float_format='%.9g',lineterminator='\n',**kw)
def prep(folder,p,policy,lag=0,report=None,account_path=None):
    folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
    n=len(p['ids'])
    start=time.time()
    if report is not None:
        report=Path(report)
        reg={k:v for k,v in p.items() if v.ndim==1}
        reg.update({'tender'+str(j+1):u for j,u in enumerate(p['tenders'])})
        reg.update(split=parents(n))
        table(report/'parents.csv',pd.DataFrame(reg))
        table(report/'rules.csv',pd.DataFrame([asdict(q) for q in policy]))
        table(report/'dates.csv',pd.DataFrame([dict(day=d,review=mark_time(d),period=mark_time(vintage(lag)[d][0]),
                 release=mark_time(vintage(lag)[d][1]),security=mark_time(prev_open(d)),end90=mark_time(d+90)) for d in DATES]))
    accounts=[]
    for j,q in enumerate(policy):
        v=run(p,q)
        f=public_features(p,v,lag);y=outcomes(v,lag)
        assert all(np.isfinite(a).all() for a in f.values())
        # Keep transactions, state and labels entirely separate. Profit and price forecasts excluded.
        np.savez(folder/(q.name+'_x.npz'),**f)
        np.savez(folder/(q.name+'_y.npz'),**y)
        if account_path is not None:
            for t in [90,180,PUT,365,U,V,W,T]:
                s=v['snap'][t]
                accounts.append(pd.DataFrame(dict(branch=q.name,parent=p['ids'],day=t,
                    common_issued=s['shares'],net_common_usd=s['net_cash']/100,
                    btc_sold=v['flow']['sale'][:t+1].sum(axis=0),
                    strc_outstanding=s['strc'],stop_day=s['stop'],stop_reason=s['code'],
                    unmet_usd=s['gap']/100,preferred_omitted_usd=s['missed']/100,
                    pending_usd=s['pending']/100,cash_usd=s['cash']/100,reserve_usd=s['reserve']/100)))
        if report is not None:
            g=dict(name=q.name,id=p['ids'],stop=y['stop'],payment_code=y['code'],
               omitted_dividends=v['snap'][T]['missed']/100,btc_sold=y['observed'][:,0],
               issue_at_365=v['snap'][365]['shares'],issued_to_end=v['snap'][T]['shares'],
               sold_to_end=v['flow']['sale'].sum(axis=0),episodes=(y['evt']>0).sum(axis=1))
            frame=pd.DataFrame(g)
            if j==0:totals=[]
            totals.append(frame)
        print(q.name,lag,'paths',n,'at risk',y['live'].sum(),'events',y['sale'].sum(),y['pay'].sum(),'elapsed',round(time.time()-start,1),flush=True)
        del v,f,y
    if report is not None:table(report/'branch_totals.csv.gz',pd.concat(totals,ignore_index=True).rename(columns={'btc_sold':'sold90'}))
    if accounts:table(account_path,pd.concat(accounts,ignore_index=True))
def load(folder,policy=None,subset=None):
    # Rows are in branch-major order. A parent is always kept intact across branches and dates.
    if policy is None:policy=branches()
    def join(tag):
        result={}
        for j,q in enumerate(policy):
            with np.load(Path(folder)/(q.name+'_'+tag+'.npz')) as f:
                for k in f.files:
                    data=f[k] if subset is None else f[k][subset]
                    size=len(data)
                    if j==0:result[k]=np.empty((size*len(policy),)+data.shape[1:],data.dtype)
                    result[k][j*size:(j+1)*size]=data
        return result
    return join('x'),join('y')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder')
    p.add_argument('--report',default=str(ROOT/'results'))
    p.add_argument('--lag',type=int,choices=[0,7,14],default=0)
    args=p.parse_args()
    prep(args.folder,market(2000),branches()+additional() if not args.lag else branches(),args.lag,None if args.lag else args.report)


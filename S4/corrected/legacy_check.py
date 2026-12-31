"""Replay the prior development tape only. No earlier holdout or challenge paths."""
from generate import *
import legacy_markets
def legacy(out,source=None):
    p=dict(np.load(source)) if source else legacy_markets.make_markets()
    p['tenders']=np.ones((4,len(p['ids'])))
    prior=pd.read_csv(ROOT/'baseline/step2_windows.csv.gz')
    policies=[Rule('short'),Rule('long',look=365),Rule('refill',refill=True),
        Rule('backstop4',board='btc',delay=4),Rule('dual',channel='dual'),
        Rule('paced_sale',look=365,board='btc',lead=-1,gradual=True),
        Rule('wait20',look=365,board='btc',lead=-1,wait=20)]
    rows=[]
    for q in policies:
        v=run(p,q,end=W)
        counts=prior[(prior.branch==q.name)&(prior.horizon==90)]
        # Only the first 80 complete reviews of Step 2 are eligible. Pad solely for
        # the shape expected by the label helper. No padded cell enters a compared window.
        tail=T-W
        v['flow']['sale']=np.pad(v['flow']['sale'],((0,tail),(0,0)))
        v['cum']['omitted']=np.pad(v['cum']['omitted'],((0,tail),(0,0)),mode='edge')
        y=outcomes(v)
        for j,x in enumerate(counts.itertuples()):
            assert x.review==mark_time(DATES[j])
            flag=y['sale'][:,j];stop=y['pay'][:,j];live=y['live'][:,j]
            cells=np.array([(flag&~stop).sum(),(flag&stop).sum(),(stop&~flag).sum(),(live&~flag&~stop).sum()])
            diff=cells-[x.event_service,x.event_and_stop,x.stop_first,x.complete_below]
            rows.append(dict(branch=q.name,date=x.review,eligible=live.sum(),max_count_error=np.abs(diff).max()))
            assert (diff==0).all(),(q.name,x.review,diff)
    table(Path(out)/'legacy_reconciliation.csv',pd.DataFrame(rows))
if __name__=='__main__':
    import sys
    legacy(*sys.argv[1:])


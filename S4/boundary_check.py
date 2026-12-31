"""Audit only the observed inventory boundary. No new seed or data-dependent cutoff."""
from pathlib import Path
import sys,io,contextlib
where=Path(__file__).resolve().parent
sys.path.insert(0,str(where/'boundary'))
from independent_design import *
def check(destination):
    verify_lock()
    sp=register()[3]
    assert sp['family']=='cascade' and sp['replicate']==1
    p,pols=independent(sp)
    j=452
    p={k:a[...,j:j+1] for k,a in p.items()}
    q=pols[7]
    assert q.name=='paced'
    output=[]
    with contextlib.redirect_stdout(io.StringIO()):
        v=run(p,q)
    gross=v['flow']['sale'].cumsum(axis=0).ravel()
    assert np.all(gross<=q.initial_btc)
    assert mark_time(np.where(gross==q.initial_btc)[0][0])=='2028-06-02'
    fit=readfile(ROOT/'results','models')
    op=readfile(ROOT/'results','operating')
    for lag in [0,7,14]:
        with contextlib.redirect_stdout(io.StringIO()):
            x=public_features(p,v,lag)
            y=outcomes(v,lag)
        zero=(x['btc_disclosed']==0)&y['live']
        assert zero.sum()==14-lag//7
        assert not any(y[k][zero].any() for k in ['sale','low05','high2','high5','fixed','sale180','sale365'])
        prev=x['btc_disclosed'][0,np.flatnonzero(zero[0])[0]-1]
        for e in ['pay','sale']:
            for k in ['basic','uses','access']:
                base=predict_linear(x,fit[e][k])
                th=op[e]['thresholds'][k]
                a0,_,_,d0=decisions(base>=th,normalize(y,e))
                for alt,quantity in [('one_satoshi',1.e-8),('one_BTC',1.),('last_positive_report',float(prev))]:
                    xx={key:v.copy() for key,v in x.items()}
                    for f in ['sales7','reported_sales28','gap_coins']:
                        xx[f][zero]*=1.e-8/quantity
                    s=predict_linear(xx,fit[e][k])
                    a,_,_,d=decisions(s>=th,normalize(y,e))
                    output.append(dict(family=sp['family'],replicate=1,parent=j,branch=q.name,lag_days=lag,
                           endpoint=e,model=k,divisor=alt,quantity_BTC=quantity,empty_reviews=zero.sum(),
                           changed_flags=int(((s>=th)!=(base>=th)).sum()),changed_openings=int((d!=d0).sum()),
                           events=a['events'][0],alerts=a['alerts'][0],loss=a['loss'][0],loss_change=a['loss'][0]-a0['loss'][0]))
    table(Path(destination)/'zero_sensitivity.csv',pd.DataFrame(output))
if __name__=='__main__': check(Path(sys.argv[1]) if len(sys.argv)>1 else where/'summary')

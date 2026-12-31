"""Retrospective discovery of market conditions in which dated cash incurs higher loss.
The exogenous inputs in this diagnostic are never supplied to an investor or the warning rules.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from ema_workbench.analysis import prim
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'S4/boundary'))
import independent_design as ind

def differences(source, inputs, ep):
    f=pd.read_csv(source)
    z=f.loc[f.endpoint==ep].pivot(index='parent',columns='model',values='loss')
    # Loss is measured in increments of 0.05 per path and averaged over 12 policies.
    a=(z.uses-z.basic).to_numpy()*240
    np.testing.assert_allclose(a,a.round(),atol=1e-4,rtol=0)
    return inputs.loc[z.index].reset_index(drop=True).astype(float), a.round()/240

def main(out):
    ind.verify_lock()
    out.mkdir(parents=True,exist_ok=True)
    src=pd.read_csv(BASE/'S3/results/parents.csv').set_index('ids')
    # Omit actual, an exact duplicate of tender1, the arbitrary id, and the split.
    ten=[f'tender{i}' for i in range(1,5)]
    features=[v for v in src.columns if v not in ('actual','split')]
    train=src.loc[src.split=='audit',features]
    results=[]
    records=[]
    for ep in ('pay','sale'):
        xx,d=differences(BASE/'S3/results/main_parents.csv',train,ep)
        assert len(xx)==400
        y=d>0
        problem=prim.Prim(xx,y,peel_alpha=.05,paste_alpha=.05,mass_min=.05)
        b=problem.find_box()
        tr=b.peeling_trajectory
        ok=tr[(tr.res_dim>0)&(tr.res_dim<=4)&(tr.density>y.mean())&(tr.mass>=.05)].copy()
        if ok.empty:raise ValueError('No informative box for '+ep)
        pick=int((2*ok.k/(ok.n+y.sum())).idxmax())
        b.select(pick)
        limits=b.box_lims[pick]
        restrictions={}
        for col in features:
            lo,hi=limits[col].iloc[:2]
            a,z=problem.box_init[col].iloc[:2]
            if lo!=a or hi!=z:
                restrictions[col]=(float(lo) if lo!=a else None,float(hi) if hi!=z else None)
        def membership(x):
            match=np.ones(len(x),bool)
            for col,(lo,hi) in restrictions.items():
                if lo is not None:match &= x[col].to_numpy()>=lo
                if hi is not None:match &= x[col].to_numpy()<=hi
            return match
        assert np.array_equal(np.flatnonzero(membership(xx)),np.sort(b.yi))
        for col,(lo,hi) in restrictions.items():
            records.append(dict(endpoint=ep,field=col,lower=lo,upper=hi))
        def summarize(rep,inside,delta,exercise):
            for tag,m in [('all',np.ones(len(delta),bool)),('inside',inside),('outside',~inside),
                          ('none',exercise==0),('half',exercise==.5),('full',exercise==1)]:
                a=delta[m]
                results.append(dict(endpoint=ep,sample=rep,group=tag,markets=len(a),
                    higher=int((a>0).sum()),equal=int((a==0).sum()),lower=int((a<0).sum()),
                    fraction_higher=(a>0).mean(),mean_difference=a.mean(),
                    dated_regret=np.maximum(a,0).mean(),pooled_regret=np.maximum(-a,0).mean()))
        summarize('development',membership(xx),d,xx.tender1.to_numpy())
        pool=[]
        for spec in ind.register():
            if spec['family']!='ordinary':continue
            p,rules=ind.independent(spec)
            assert len(rules)==12
            a=pd.DataFrame({k:p[k] for k in features if k not in ten})
            for name,values in zip(ten,p['tenders']):a[name]=values
            rep=spec['replicate']
            f=BASE/'S4/final/blocks'/f'ordinary_{rep}_parents.csv'
            test,delta=differences(f,a,ep)
            mask=membership(test)
            summarize(f'ordinary{rep}',mask,delta,test.tender1.to_numpy())
            pool.append((mask,delta,test.tender1.to_numpy()))
        summarize('ordinary',*(np.concatenate(seq) for seq in zip(*pool)))
    pd.DataFrame(records).to_csv(out/'conditions.csv',index=False)
    pd.DataFrame(results).to_csv(out/'vulnerabilities.csv',index=False,float_format='%.10g')
    print(pd.DataFrame(records).to_string(index=False))
    print(pd.DataFrame(results).query('sample=="ordinary"').to_string(index=False))
if __name__=='__main__':main(Path(sys.argv[1]))

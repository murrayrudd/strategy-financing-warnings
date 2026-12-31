"""Replay secondary PRIM alternatives on the original 3,000 ordinary markets, usual releases."""
from pathlib import Path
import json, sys, tempfile, os
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'
import pandas as pd
import numpy as np
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'S4/boundary'))
import independent_design as ind

def main(out):
    ind.verify_lock()
    fits={ep:json.loads((out/(ep+'.json')).read_text()) for ep in ('pay','sale')}
    results=[]
    for spec in ind.register():
        if spec['family']!='ordinary': continue
        rep=spec['replicate']
        p,rules=ind.independent(spec)
        with tempfile.TemporaryDirectory() as panel:
            ind.prep(panel,p,rules)
            x,y=ind.load(panel,rules)
        # Use 64-bit comparisons for the continuous split midpoints used by Workbench.
        inputs={k:x[k].astype('float64') for k in dict.fromkeys(ind.ACCESS)}
        for ep,runs in fits.items():
            o=ind.normalize(y,ep)
            for name,record in runs.items():
                values=ind.prim_score(inputs,record['boxes'])
                a=ind.decisions(values>=record['threshold'],o)[0]
                results.append(dict(endpoint=ep,model=name,replicate=rep,paths=len(a['events']),
                    **{k:a[k].sum() for k in ['events','timely','alerts','missed','false','before_first','loss']}))
        del inputs,x,y,p
    df=pd.DataFrame(results)
    df.to_csv(out/'by_replication.csv',index=False,float_format='%.10g')
    means=df.drop(columns=['replicate']).groupby(['endpoint','model'],sort=False).sum()
    means['loss_per_case']=means.loss/means.paths
    means['coverage']=means.timely/means.events
    means['reviews_per_case']=means.alerts/means.paths
    means.loc['pay','before_first']=np.nan
    reference=pd.read_csv(BASE/'S4/summary/benchmarks.csv').query("family=='ordinary' and model=='prim'").set_index('endpoint')
    for ep in fits:
        a=means.loc[(ep,'prim')]
        for k in ['events','timely','alerts','missed','false']:
            assert a[k]==reference.loc[ep,k],k
        assert abs(a.loss_per_case-reference.loc[ep,'loss'])<1e-8
    means.to_csv(out/'comparisons.csv',float_format='%.10g')
    print(means.to_string())

if __name__=='__main__':main(Path(sys.argv[1]))

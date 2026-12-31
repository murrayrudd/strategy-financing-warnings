"""Paired descriptive intervals from simulated market clusters with original seeds."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parent/'S4'/'boundary'))
import pandas as pd,numpy as np
from decision import paired,register
folder=Path(sys.argv[1]) if len(sys.argv)>1 else here/'results'
df=pd.read_csv(folder/'paired_cases.csv.gz')
rows=[]
def cmp(data,e,ref,group):
    subset=data[(data.endpoint==e)&data.model.isin([ref,'uses'])].copy()
    subset['model']=subset.model.replace({ref:'basic'})
    f=subset.groupby(['rep','market','model','endpoint'])[['alerts','events','loss']].mean().reset_index().rename(columns={'market':'parent'})
    samples=[]
    for spec in register()[:3]:
        res,ok,load=paired(f[f.rep==spec['replicate']],e,spec['n'],spec['bootstrap_seed'])
        samples.append(res)
    for l,series in zip(['observed','equal'],np.mean(samples,axis=0)):
        lo,hi=np.quantile(series[1:],[.025,.975])
        rows.append([group,e,ref,l,series[0],lo,hi])
orig=df[~df.policy.isin(['wait0','wait5','wait10'])]
for e in ['pay','sale']:
    for ref in ['basic','horizons','transferable']:
        cmp(orig,e,ref,'original')
for n in [0,5,10,20]:
    alt=df[df.policy=='wait'+str(n)]
    cmp(alt,'sale','basic','annual_'+str(n))
    cmp(pd.concat([orig[orig.policy!='wait20'],alt]),'sale','basic','twelve_'+str(n))
result=pd.DataFrame(rows,columns=['design','endpoint','comparison','workload','delta','low','high'])
result.to_csv(folder/'loss_intervals.csv',index=False)
print(result.round(4).to_string(index=False))

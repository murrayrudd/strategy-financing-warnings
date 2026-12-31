from pathlib import Path
import pandas as pd
import numpy as np
base=Path(__file__).resolve().parent.parent
def data(n,**kw):
 f=pd.read_csv(base/'S4'/'summary'/(n+'.csv'))
 for k,v in kw.items():f=f[f[k].isin(v if isinstance(v,list) else [v])]
 return f
def ord0(n,**kw):return data(n,family='ordinary',delay=0,**kw)
def show(n,cols='',**kw):
 f=data(n,**kw)
 if cols:f=f[cols.split()]
 print(f.round(4).to_string(index=False))

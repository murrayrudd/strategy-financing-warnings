"""Reuse only previously examined training markets and rebase them on the frozen close."""
import os, sys, csv, hashlib, json
from pathlib import Path
from datetime import date,timedelta
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'baseline'),str(ROOT/'prior')]
from freeze import make_context, replay, read, CUTOFF
from rdm_design import design, external_path, START
from date_rules import is_open,following
from contracts import advance
C=make_context()
START2=date.fromisoformat(CUTOFF[:10])
def ix(s):return (date.fromisoformat(s)-START2).days
T=ix("2028-09-15")
days=[START2+timedelta(days=d) for d in range(T+40)]
def step(d,n,cal='FED_NY'):
    return (advance(days[d],n,cal)-START2).days
PUT=ix(C['notes'][0]['first_put'])
U=ix('2028-03-01')
V=ix('2028-06-01')
W=T
Z=ix('2029-06-15')
DAYS=[PUT,U,V,W,Z]
EQ='US_EQUITY'
B='FED_NY'
opens=[is_open(x,EQ) for x in days]
bank=[is_open(x,B) for x in days]
mkt=C['market']
BTC=float(mkt['btc_hour_end'])
MSTR=float(mkt['mstr'])
STRC=float(mkt['strc'])
initial=C['last']
H=float(initial['btc_end'])
R0=float(initial['reserve_end_m'])*1e6
A0=float(initial['cash_end_m'])*1e6
R=float([e for e in replay(C).logs if e['at_et']<=CUTOFF][-1]['end_reserve_usd'])
N0=int(C['shares']['STRC'])
F0=float(C['floor'])
def training():
    main=design(2000,20261022,'main')
    selected=set(np.random.default_rng(71926).permutation(2000)[:1500])
    return [x for j,x in enumerate(main) if j in selected]
def check_inputs():
    for l in (ROOT/'baseline/meta/input_hashes.txt').read_text().splitlines():
        h,name=l.split()
        assert hashlib.sha256((ROOT/'baseline'/name).read_bytes()).hexdigest()==h,name
    p=ROOT/'prior/data/historical'
    assert hashlib.sha256((p/'Bitcoin_daily_2014_2025.csv').read_bytes()).hexdigest()==json.loads((p/'provenance.json').read_text())['filtered_sha256']
def extract(x):
    p=external_path(x)
    # Truncate only AFTER generating the full original path. Demeaning uses its original length.
    a=np.array([[float(p[d][k]) for k in ('btc','multiple','capacity','strc_price')] for d in days[:T+1]])
    b=BTC*a[:,0]/a[0,0]
    stock=MSTR*b/BTC*a[:,1]/a[0,1]
    pref=np.maximum(1.,STRC+(a[:,3]-a[0,3]))
    return np.array([b,stock,a[:,2],pref])
def make_markets(workers=5):
    check_inputs()
    sel=training()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        z=list(pool.map(extract,sel,chunksize=10))
    tape=np.ascontiguousarray(np.stack(z,axis=2))
    return dict(b=tape[0],s=tape[1],k=tape[2],p=tape[3],
           cap=np.array([x['capacity'] for x in sel]),actual=np.array([x['put_fraction'] for x in sel]),
           ids=np.array([x['id'] for x in sel]),family=np.array([x['path_family'] for x in sel]),
           linked=np.array([x['linked'] for x in sel]))
if __name__=='__main__':
    a=make_markets()
    np.savez(sys.argv[1],**a)
    print(T,PUT,U,V,W,Z,step(PUT,-2),step(PUT,-20),len(a['ids']),R,F0)


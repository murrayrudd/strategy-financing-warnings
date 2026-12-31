"""Frozen opening and dated calendar constants for the development exercise."""
import os, sys, csv, hashlib, json
from pathlib import Path
from datetime import date,timedelta
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'baseline'),str(ROOT/'prior')]
from freeze import make_context, replay, read, CUTOFF

from date_rules import is_open,following
from contracts import advance
C=make_context()
START2=date.fromisoformat(CUTOFF[:10])
def ix(s):return (date.fromisoformat(s)-START2).days
T=ix("2028-12-07")
days=[START2+timedelta(days=d) for d in range(T+40)]
def step(d,n,cal='FED_NY'):
    return (advance(days[d],n,cal)-START2).days
PUT=ix(C['notes'][0]['first_put'])
U=ix('2028-03-01')
V=ix('2028-06-01')
W=ix("2028-09-15")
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

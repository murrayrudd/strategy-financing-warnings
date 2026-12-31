"""Independent arithmetic check. No simulation imports. Uses integer twentieths of one loss unit."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
base=Path(__file__).resolve().parent
config=json.loads((base/'design.json').read_text())
blocks=Path(sys.argv[1]) if len(sys.argv)>1 else base/'blocks'
src=Path(sys.argv[2]) if len(sys.argv)>2 else base/'results'
comp=pd.read_csv(src/'comparisons.csv').set_index(['family','delay','endpoint','scenario','cost','metric'])
reg=pd.read_csv(src/'regret.csv').set_index(['family','delay','endpoint','scenario','choice','rule'])
tests=pd.read_csv(src/'tests.csv').set_index('test')
perf=pd.read_csv(src/'losses.csv').set_index(['family','delay','endpoint','scenario','rule'])
def agree(a,b):
    np.testing.assert_allclose(a,b,rtol=0,atol=1e-8)
def unpack(z):
    a=z.astype('int32')
    ev,good,alert,false,renew,late,before,stops,hits,put_open,put_false,put_renew=np.moveaxis(a,-2,0)
    assert (ev>=good).all() and (good+late+false==alert).all()
    assert (alert<=3).all() and (renew<=alert).all() and (before<=good).all()
    assert (stops>=hits).all() and (put_open>=hits+put_false).all()
    assert (ev[...,0:1,:]==ev).all()
    return ev,good,alert,20*false+2*alert+3*renew
def verify_cell(fam,lag,ep,tag,z):
    ev,good,op,b=unpack(z)
    out=[]
    for cost in (2,5,10):
        if cost!=5 and (tag=='omit_wait20' or (ep=='sale' and tag!='draw')):continue
        losses=20*cost*(ev-good)+b
        lr=losses.mean(axis=1)/20
        for i,j,k in [(1,0,'gap'),(1,2,'vs_projection')]:
            key=(fam,lag,ep,tag,cost,k)
            vec=(lr[:,i,:]-lr[:,j,:]).mean(axis=1)
            agree(comp.loc[key,['mean','rep1','rep2','rep3']].to_numpy(float),[vec.mean(),*vec])
            alt=np.zeros_like(lr)
            levels=op.sum(axis=(1,3))
            for m in (i,j):
                w=np.minimum(levels[:,i],levels[:,j])/np.maximum(levels[:,m],1)
                ref=cost*ev[:,:,m,:].mean(axis=1)
                alt[:,m,:]=lr[:,m,:]*w[:,None]+(1-w[:,None])*ref
            agree(comp.loc[(*key[:-1],'equal_'+k),'mean'],(alt[:,i,:]-alt[:,j,:]).mean())
        if cost!=5:continue
        all_loss=np.concatenate([lr,(cost*ev[:,:,0,:].mean(axis=1))[:,None,:]],axis=1)
        for i,name in enumerate(['basic','uses','horizons','none']):
            if i<3:agree(perf.loc[(fam,lag,ep,tag,name),'loss'],lr[:,i].mean())
            for choice,n in [('two',2),('four',4)]:
                if i>=n:continue
                v=all_loss[:,i,:]-np.min(all_loss[:,:n,:],axis=1)
                row=reg.loc[(fam,lag,ep,tag,choice,name)]
                agree([row['mean'],row['p95'],row['maximum']],[v.mean(),np.percentile(v,95),v.max()])
    return 1

def bootstrap(z,indices):
    ev,good,op,b=unpack(z)
    out=[]
    for r,idx in enumerate(indices):
        def avg(v,j):
            d=v[r,:,j,:].mean(axis=0)
            return np.r_[d.mean(),d[idx].mean(axis=1)]
        L=lambda j:avg(b,j)/20+5*(avg(ev,j)-avg(good,j))
        x,y=L(0),L(1)
        x0,y0=avg(op,0),avg(op,1)
        no=5*avg(ev,0)
        cap=np.minimum(x0,y0)
        out.append([y-x,cap*((y-no)/y0-(x-no)/x0)])
    return np.array(out).mean(axis=0)
def check_test(name,array):
    for kind,values in zip(['observed','equal'],array):
        row=tests.loc[name+'_'+kind]
        agree([row['mean'],row.lo,row.hi],[values[0],*np.quantile(values[1:],[.025,.975])])
n=0
for i,f in enumerate(config['families']):
    a=np.stack([np.load(blocks/f'{f}_{r}_draw.npz')['counts'] for r in (1,2,3)])
    for j,lag in enumerate([0,7,14]):
        for k,ep in enumerate(('pay','sale')):
            n+=verify_cell(f,lag,ep,'draw',a[:,j,:,k])
            if f!='contingent':
                n+=verify_cell(f,lag,ep,'omit_wait20',np.delete(a[:,j,:,k],8,axis=1))
    if i:continue
    pol=np.load(blocks/'ordinary_1_draw.npz')['policies']
    assert pol[8]=='wait20'
    idx=[np.random.default_rng(config['bootstrap_seed']+r).integers(0,1000,(2000,1000),dtype='int32') for r in (1,2,3)]
    check_test('sale_all',bootstrap(a[:,0,:,1],idx))
    check_test('sale_without_wait20',bootstrap(np.delete(a[:,0,:,1],8,axis=1),idx))
    future={}
    for pct in config['exercise_percent']:
        g=np.stack([np.load(blocks/f'ordinary_{r}_t{pct}.npz')['counts'][0] for r in (1,2,3)])
        for k,ep in enumerate(('pay','sale')):n+=verify_cell(f,0,ep,'t'+str(pct),g[:,:,k])
        if pct in [0,50,100]:future[pct]=bootstrap(g[:,:,0],idx)
        assert np.array_equal(a[:,0,:,0,:,9,:],g[:,:,0,:,9,:])
        if pct==80:
            by_policy=g[:,:,0,1,7].sum(axis=(0,2))
            assert list(pol[by_policy>0])==['dual']
    small=(2*future[0]+3*future[50])/5
    check_test('pay_lower',small)
    check_test('pay_full',future[100])
    check_test('pay_full_minus_lower',future[100]-small)
assert n==82 and len(tests)==10
print('Verified all 82 settings, two- and four-rule regret, all 10 test estimates and all 20 interval endpoints.')

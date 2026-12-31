"""Exploratory PRIM sensitivity, separate from the prespecified comparisons.
Usage from the root: python -B sensitivity/fit.py PANEL_DIR NEW_OUTPUT_DIR pay (or sale)
"""
from pathlib import Path
from importlib.metadata import version
import os, sys, json
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'
import pandas as pd
import numpy as np
from ema_workbench.analysis import prim as workbench
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'S3'))
import scoring as s

def workbench_rules(frame, truth, variant):
    # EMA allows the trajectory to use all variables. Restrict the selected point
    # to four dimensions. The custom routine instead enforces the cap while peeling.
    step, minimum = (.10,.025) if variant=='ema10' else (.05,.05)
    model=workbench.Prim(frame.copy(),truth.copy(),peel_alpha=step,paste_alpha=step,mass_min=minimum)
    boxes=[]
    for i in range(3):
        box=model.find_box()
        if box is None: break
        tr=box.peeling_trajectory
        base=tr.iloc[0]
        if base.k<25: break
        ok=tr[(tr.res_dim>0)&(tr.res_dim<=4)&(tr.mass>=minimum)].copy()
        if variant=='earlier':
            # Earlier Strategy paper: same density/coverage selection as fit_boxes.
            ok=ok[ok.density>=truth.mean()+.025]
            if ok.empty:break
            high=ok[ok.density>=.90]
            choice=(high.sort_values(['coverage','density'],ascending=False) if not high.empty
                    else ok.sort_values(['density','coverage'],ascending=False)).index[0]
        else:
            ok=ok[ok.density>base.density].copy()
            if ok.empty:break
            # Compute F1 against events among the rows still eligible for this box.
            choice=(2*ok.k/(ok.n+base.k)).idxmax()
        box.select(int(choice))
        bounds=box.box_lims[int(choice)]
        rule={}
        for name in frame.columns:
            lo,hi=bounds[name].iloc[:2]
            a,z=model.box_init[name].iloc[:2]
            if lo!=a or hi!=z:
                rule[name]=[float(lo) if lo!=a else None,float(hi) if hi!=z else None]
        idx=np.array(box.yi)
        expected=s.rule_mask({k:frame[k].to_numpy() for k in set(rule)|{'price'}},rule)
        eligible=model.yi_remaining
        assert np.array_equal(np.sort(idx),np.sort(eligible[expected[eligible]]))
        assert len(idx)==tr.loc[choice,'n']
        boxes.append(dict(rule=rule,count=len(idx),events=int(truth[idx].sum()),
                          density=float(truth[idx].mean()),fit_sample=len(truth)))
    return boxes

def fit(panel,out,ep):
    assert version('ema-workbench')=='3.0.0'
    assert ep in ('pay','sale')
    out.mkdir(parents=True,exist_ok=True)
    x,y=s.load(panel,subset=np.flatnonzero(s.parents()=='fit'))
    # Draw the same 140,000 at-risk weeks, in the same order, as the custom run.
    ii=np.flatnonzero(y['live'])
    ii=np.sort(np.random.default_rng(77103).choice(ii,140000,replace=False))
    data=pd.DataFrame({k:x[k].ravel()[ii].astype('float64') for k in dict.fromkeys(s.ACCESS)})
    target=y[ep].ravel()[ii].astype(bool)
    stored=s.readfile(BASE/'S3/results','models')[ep]['prim']
    assert json.loads(json.dumps(s.prim(x,y[ep],y['live'])))==stored
    del x,y
    scores={'prim':stored}
    if ep=='pay':
        # Audit Workbench 3.0.0's initial ranking with all features treated as real.
        checks=[]
        for step,floor in [(.05,.05),(.10,.025)]:
            model=workbench.Prim(data.copy(),target.copy(),peel_alpha=step,paste_alpha=step,mass_min=floor)
            box=model._prim_box_klass(model,model.box_init,model.yi_remaining[:])
            choices=[]
            for j,name in enumerate(model.x_float_colums):
                for idx,limits in model._real_peel(box,name,j,model.x_float):
                    gain=model.obj_func(model,model.y[box.yi],model.y[idx])
                    choices.append((gain,name,len(idx),int(model.y[idx].sum())))
            gain,k,n,hits=max(choices)
            checks.append(dict(step=step,minimum=floor,variable=k,retained=n,events=hits,
                               mass=n/len(target),gain=gain,admissible=(n/len(target)>=floor)))
        pd.DataFrame(checks).to_csv(out/'initial_peel.csv',index=False)
    for name in ('ema10','ema05','earlier'):
        print('Fitting',ep,name,flush=True)
        scores[name]=workbench_rules(data,target,name)
        print(name,[(b['count'],round(b['density'],4)) for b in scores[name]],flush=True)
    x,y=s.load(panel,subset=np.flatnonzero(s.parents()=='tune'))
    obj=s.normalize(y,ep)
    tuned={}
    for name,boxes in scores.items():
        v=s.prim_score({k:x[k].astype('float64') for k in dict.fromkeys(s.ACCESS)},boxes)
        grid=[]
        for t in s.candidates('prim',v,y['live']):
            cost=s.compact(s.decisions(v>=t,obj)[0])
            grid.append(dict(model=name,threshold=t,**cost))
        picked=s.choose(pd.DataFrame(grid))
        tuned[name]=dict(boxes=boxes,threshold=float(picked.threshold),tuning_loss=float(picked.risk))
    assert tuned['prim']['threshold']==s.readfile(BASE/'S3/results','operating')[ep]['thresholds']['prim']
    with (out/(ep+'.json')).open('x') as f:
        json.dump(tuned,f,indent=2,allow_nan=False)
        f.write('\n')

if __name__=='__main__':
    fit(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

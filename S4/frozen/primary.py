"""Main comparison for independent testing, designated after development checks."""
from evaluate import *
def primary(x,y,pols,ids,model_dir,output,tag,seed=512661):
    n=len(ids)
    op=readfile(model_dir,'operating');trained=readfile(model_dir,'models')
    idx=boot_idx(n,seed)
    rows=[];per=[];cost=[];removed=[];traces=[];tall=[];ablation=[]
    for e in ['sale','pay']:
        o=normalize(y,e)
        act={};mix={}
        for k in ('basic','uses','access'):
            s=predict_linear(x,trained[e][k])
            a,sel,times,dates=decisions(s>=op[e]['thresholds'][k],o)
            act[k]=a
            mix[k]=combined(op[e]['mix'][k],s,o)
            per.append(dict(endpoint=e,model=k,**stats(a,sel,times,o,e)))
            for r in [1,2,3,4,5,7.5,10,15,20]:
                cost.append(dict(endpoint=e,model=k,ratio=r,loss=(a['burden']+r*a['missed']).mean(),
                          never=r*a['events'].mean()))
            for j,q in enumerate(pols):
                part=slice(j*n,(j+1)*n)
                tall.append(dict(endpoint=e,model=k,branch=q.name,**stats(a,sel,times,o,e,part)))
            if k in ('uses','basic'):
                for i,v in enumerate(ids):
                    vals={z:float(a[z][i::n].mean()) for z in ['loss','events','timely','missed','burden','alerts','false','uncertain','lead1','lead30']}
                    traces.append(dict(endpoint=e,model=k,parent=v,**vals))
        a,b=act['basic'],act['uses']
        rows.append(contrast(a,b,n,idx,e,'cash_vs_basic'))
        rows.append(budget_match(a,b,n,idx,e))
        rows.append(contrast(mix['basic'],mix['uses'],n,idx,e,'frozen_mix'))
        rows.append(contrast(a,act['access'],n,idx,e,'access_vs_basic'))
        for k,q in enumerate(pols):
            if len(pols)==1:break
            keep=(np.arange(len(a['events']))//n!=k)
            aa={u:v[keep] for u,v in a.items()};bb={u:v[keep] for u,v in b.items()}
            d=(bb['loss']-aa['loss']).reshape(-1,n).mean(axis=0)
            low,high=ci(d,idx)
            removed.append(dict(endpoint=e,omitted=q.name,delta=d.mean(),lo=low,hi=high))
        # Alert-loss crossover and branch weight tipping. The remaining policies share weight equally.
        effects=(b['loss']-a['loss']).reshape(-1,n).mean(axis=1)
        if len(effects)>1:
            for j,v in enumerate(effects):
                other=(effects.sum()-v)/(len(effects)-1)
                w=other/(other-v) if abs(other-v)>1e-12 else np.nan
                ablation.append(dict(endpoint=e,branch=pols[j].name,model_delta=v,
                               remaining_average=other,break_even_weight=w if 0<=w<=1 else np.nan))
    for k,r in [('contrasts',rows),('performance',per),('cost',cost),('parents',traces),('policy',tall),
              ('drop',removed),('weights',ablation)]:
        if r:table(Path(output)/(tag+'_'+k+'.csv'),pd.DataFrame(r))
def main(folder,report):
    ids=np.flatnonzero(parents()=='audit')
    for lag in ('','7','14'):
        x,y=load(str(folder)+lag,subset=ids)
        primary(x,y,branches(),ids,report,report,'main'+lag)
        del x,y
if __name__=='__main__':
    import sys
    main(*sys.argv[1:])


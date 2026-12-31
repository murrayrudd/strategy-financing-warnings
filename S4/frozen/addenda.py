"""Additional development summaries for the final primary pair and reporting convention."""
from independent_design import robustness
from primary import *
def summarize(x,y,output,name):
    fit=readfile(ROOT/'results','models');op=readfile(ROOT/'results','operating')
    rows=[]
    for e in ['sale','pay']:
        for k in ['basic','uses','access']:
            flag=predict_linear(x,fit[e][k])>=op[e]['thresholds'][k]
            for group,filt in [('all',y['live']),('no_reported_sales_28d',x['reported_sales28']==0),
                        ('recent_sales_28d',x['reported_sales28']>0),('due_90d',x['due90']==1),
                        ('no_due_90d',x['due90']==0)]:
                ok=y['live']&filt
                hit=(ok&y[e]).sum();caught=(flag&ok&y[e]).sum()
                rows.append(dict(endpoint=e,model=k,group=group,eligible=ok.sum(),flagged=(ok&flag).sum(),
                    events=hit,caught=caught,recall=divide(caught,hit),precision=divide(caught,(ok&flag).sum())))
    table(Path(output)/(name+'_subsets.csv'),pd.DataFrame(rows))
    stats=[]
    for k,filt in [('all',y['live']),('positive_volume',y['observed']>0),('reached_1pct',y['sale']),
                     ('stopped_before_1pct',y['pay']&~y['sale'])]:
        z=y['observed'][filt&y['live']].astype(float)
        stats.append(dict(group=k,n=len(z),**{f'p{q}':np.percentile(z,q) if len(z) else np.nan for q in (0,5,25,50,75,95,99,100)}))
    table(Path(output)/(name+'_gross_btc.csv'),pd.DataFrame(stats))
def make(folder,out):
    ids=np.flatnonzero(parents()=='audit')
    x,y=load(folder,subset=ids)
    robustness(x,y,out,'audit')
    summarize(x,y,out,'audit')
if __name__=='__main__':
    import sys
    make(*sys.argv[1:])

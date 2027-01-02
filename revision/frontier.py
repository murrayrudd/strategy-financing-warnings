"""Descriptive interpolation of additional workloads for the ordinary draw only."""
from study import *
def job(r):
    check()
    t,policies=m.independent(inputs('ordinary',r))
    grid=pd.read_csv(out/'calibration.csv',float_precision='round_trip')
    fixed=json.loads((out/'fixed.json').read_text())
    methods=[]
    for key in ('payA','payB','payC','payD','faceD','paceD'):
        rows=grid.loc[grid.model==key].to_dict('records')
        for b in np.arange(.25,1.51,.125):
            methods.append((key,b,calibrate(rows,b)))
            if key=='payD' and b<=1.25:
                cut=fixed['thresholds']['pay_payD']['free'][0][0]
                o=next(i['opens'] for i in rows if abs(cut-i['cut'])<1e-10)
                w=b/o
                methods.append(('random',b,[[cut,w],[1.e22,1-w]]))
    vals=[]
    for j,q in enumerate(policies):
        h=m.run(t,q);x,y=data(t,h,0);s=scorelist(fixed['models'],x,True)
        v=[];stored={};o=obj(y,'pay')
        for name,b,mixture in methods:
            score='payD' if name=='random' else name
            for cut,w in mixture:
                if w and (cut,score) not in stored:
                    stored[cut,score]=summarize(s[score],cut,o,y,'pay').sum(0)
            v.append(sum(w*stored[cut,score] for cut,w in mixture if w))
        vals.append(v)
    return [(n,b,*row) for (n,b,_),row in zip(methods,np.sum(vals,axis=0))]
if __name__=='__main__':
    out=Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:values=list(pool.map(job,range(1,4)))
    df=pd.DataFrame([v for r in values for v in r],columns=['priority','target']+FIELDS)
    g=df.groupby(['priority','target']).sum().reset_index()
    g['loss']=(g['false']+.1*g.alerts+.15*g.renew+5*(g.events-g.timely))/36000
    g['opens']=g.alerts/36000
    g['coverage']=100*g.timely/g.events
    checkrows=pd.read_csv(out/'performance.csv')
    for row in g[g.target.isin([.75,1.25])].itertuples():
        flag=row.priority=='random'
        item=checkrows.query("family=='ordinary' and sample=='draw' and delay==0 and model==@row.priority") if not flag else checkrows.query("family=='ordinary' and sample=='draw' and delay==0 and model=='payD'")
        item=item.loc[item.budget==('random' if flag else '')+str(int(100*row.target))]
        assert len(item)==1 and abs(item.iloc[0].loss-row.loss)<1e-6
    g.to_csv(out/'frontier.csv',index=False,float_format='%.10g')

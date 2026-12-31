"""Rebuild the follow-up figure and table from the independent reports."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
import pandas as pd
import numpy as np

def exhibits(src,dest):
    dest.mkdir(parents=True,exist_ok=True)
    def read(name):
        return pd.read_csv(src/(name+'.csv')).query("family=='ordinary' and delay==0")
    loss=read('losses').query("endpoint=='pay' and rule=='uses'").set_index('scenario')
    cmp=read('comparisons').query("endpoint=='pay' and cost==5").set_index(['scenario','metric'])
    rows=[]
    for n in [0,50,75,80,85,90,95,100]:
        lab='t'+str(n)
        row=dict(exercise_pct=n,first_stops=int(loss.loc[lab,'put_stops']))
        for metric in ['gap','equal_gap']:
            for key in ['mean','lo','hi']:row[metric+'_'+key]=cmp.at[(lab,metric),key]
        rows.append(row)
    f=pd.DataFrame(rows)
    f.to_csv(dest/'figure-9.csv',index=False)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.4,'axes.labelsize':9.6,
       'axes.spines.right':False,'axes.spines.top':False,'axes.linewidth':.65,'xtick.major.width':.6,
       'ytick.major.width':.6,'xtick.labelsize':8.7,'ytick.labelsize':9.2,'legend.fontsize':9,
       'legend.frameon':False,'svg.fonttype':'none','svg.hashsalt':'strategy-v5','pdf.fonttype':42,
       'text.color':'#171717','axes.edgecolor':'#333333'})
    fig=plt.figure(figsize=(6.56,3.38))
    left=fig.add_axes([.112,.211,.30,.664]);right=fig.add_axes([.504,.211,.469,.664])
    ys=np.arange(len(f))
    for ax in (left,right):
        ax.set_ylim(7.55,-.55)
        ax.set_axisbelow(True)
        ax.grid(axis='x',lw=.45,color='#d2d2d2')
        ax.set_yticks(ys)
        ax.tick_params(axis='y',length=0)
        ax.tick_params(axis='x',length=3,pad=3)
        ax.axhline(3.5,color='.56',lw=.75,ls=(0,(2,2)))
    left.set_yticklabels([str(x)+'%' for x in f.exercise_pct])
    left.set_xlim(0,8800);left.set_xticks([0,4000,8000])
    left.xaxis.set_major_formatter(FuncFormatter(lambda v,p:f'{v:,.0f}'))
    left.barh(ys,f.first_stops,height=.55,color='#a0a0a0')
    for y,v in enumerate(f.first_stops):
        left.text(200+v if v<1600 else v-210,y,f'{v:,.0f}',va='center',ha='left' if v<1600 else 'right',
                  fontsize=8.4,color='#101010')
    left.set_title('First-put shortfalls',pad=9,weight='bold',fontsize=9.4)
    left.set_ylabel('Eligible principal tendered',labelpad=3,fontsize=8.9)
    right.set_yticklabels([])
    right.spines['left'].set_visible(False)
    right.set_xlim(-1.275,.235);right.set_xticks([-1.2,-.9,-.6,-.3,0,.2])
    right.xaxis.set_major_formatter(FuncFormatter(lambda x,p:('0' if x==0 else f'{x:+.1f}'.replace('-','−'))))
    right.axvline(0,lw=.85,c='#404040')
    for key,d,form,fc,name in [('gap',-.14,'o','#171717','Observed workloads'),('equal_gap',.14,'s','white','Equal expected workloads')]:
        a=f[key+'_mean'];l=f[key+'_lo'];h=f[key+'_hi']
        right.errorbar(a,ys+d,xerr=[a-l,h-a],linestyle='none',color='#161616',marker=form,
            mec='#151515',mfc=fc,ms=4.0,mew=.85,capsize=2.2,elinewidth=.88,label=name)
    right.set_title('Mean loss, dated less pooled',pad=9,weight='bold',fontsize=9.4)
    fig.legend(loc='lower center',bbox_to_anchor=(.53,.005),ncol=2,columnspacing=1.7,handlelength=1.8,handletextpad=.5)
    for ext in ['pdf','svg','png']:
        meta={'CreationDate':None,'ModDate':None} if ext=='pdf' else ({'Date':None} if ext=='svg' else {})
        fig.savefig(dest/('figure-9.'+ext),dpi=420,metadata=meta,facecolor='white')
    plt.close(fig)
    r=read('regret').query("choice=='two'").set_index(['endpoint','scenario','rule'])
    t=read('comparisons').query('cost==5').set_index(['endpoint','scenario','metric'])
    rows=[]
    for ep,sc,label in [('pay','draw','Payment, original weights'),('pay','t0','Payment, 0% tendered'),
                         ('pay','t50','Payment, 50% tendered'),('pay','t100','Payment, 100% tendered'),
                         ('sale','draw','Sales, all policies'),('sale','omit_wait20','Sales, 11 policies')]:
        a=r.loc[(ep,sc,'basic')];b=r.loc[(ep,sc,'uses')]
        v=t.loc[(ep,sc,'equal_gap')]
        rows.append([label,a['mean'],b['mean'],a.p95,b.p95,v['mean'],v.lo,v.hi])
    pd.DataFrame(rows,columns=['Comparison','Pooled mean','Dated mean','Pooled 95th','Dated 95th',
        'Equal gap','Lower bound','Upper bound']).to_csv(dest/'table-D1.csv',index=False,float_format='%.10g')
if __name__=='__main__':
    base=Path(__file__).resolve().parent
    exhibits(Path(sys.argv[1]) if len(sys.argv)>1 else base/'results',Path(sys.argv[2]) if len(sys.argv)>2 else base/'exhibits')

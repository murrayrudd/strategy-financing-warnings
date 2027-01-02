"""Plot first-put outcomes and full-horizon relative cost using the same draws."""
from pathlib import Path
import sys, pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
root=Path(sys.argv[1])
dest=Path(sys.argv[2]); dest.mkdir(parents=True,exist_ok=True)
p=pd.read_csv(root/'performance.csv').query("sample=='cash' and model=='payD'")
c=pd.read_csv(root/'comparisons.csv').query("sample=='cash' and contrast=='equal_payD-payC' and cost==5")
plt.rcParams.update({'font.size':10.5,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.65,'axes.titlepad':10,'axes.titlesize':11.2,'axes.titleweight':'bold'})
f,axs=plt.subplots(1,2,figsize=(8.1,3.9))
f.subplots_adjust(top=.86,bottom=.286,left=.087,right=.981,wspace=.29)
for k,(op,lab,sym,ls,col) in enumerate([('70','70%','s','--','0.37'),('base','83.9%','o','-','0.04'),('95','95%','^',':','0.23')]):
    x=p[p.opening==op].sort_values('tender'); y=c[c.opening==op].sort_values('tender')
    assert len(x)==len(y)==6
    a=dict(marker=sym,linestyle=ls,color=col,ms=5.6,mfc='white' if k!=1 else 'black',mew=1.1,lw=1.6,label=lab)
    axs[0].plot(x.tender,x.put_stops,**a)
    axs[1].plot(y.tender,y.estimate,**a)
for a,t in zip(axs,['A   Shortfalls at the first put','B   Difference in loss per case']):
    a.set_title(t,loc='left')
    a.set_xlim(63,102);a.set_xticks([65,75,80,85,90,100])
    a.set_xlabel('Principal tendered (%)',labelpad=5)
    a.tick_params(length=3,pad=4)
    a.grid(axis='y',lw=.55,color='.84')
    a.set_axisbelow(True)
axs[0].set_ylim(-400,8950);axs[0].set_yticks([0,2000,4000,6000,8000])
axs[0].yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
axs[1].set_ylim(-.59,1.04);axs[1].set_yticks([-.5,-.25,0,.25,.5,.75,1.])
axs[1].axhline(0,color='.4',lw=.85,zorder=1)
axs[1].text(84,.73,'Pooled costs less',fontsize=9.5)
axs[1].text(64,-.17,'Dated costs less',fontsize=9.5)
h,l=axs[0].get_legend_handles_labels()
f.legend(h,l,loc='lower center',bbox_to_anchor=(.685,.008),ncol=3,frameon=False,columnspacing=1.6,handletextpad=.45)
f.text(.065,.056,'Opening USD Cash as % of face',ha='left',va='center')
f.savefig(dest/'Figure-10.png',dpi=360,facecolor='white')

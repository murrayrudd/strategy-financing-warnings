from load import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.4,'axes.labelsize':9.6,'axes.spines.right':False,'axes.spines.top':False,'axes.linewidth':.6,'xtick.major.width':.6,'ytick.major.width':.6,'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':9.1,'legend.frameon':False,'hatch.linewidth':.6,'svg.fonttype':'none','pdf.fonttype':42,'text.color':'#111111','axes.edgecolor':'#333333'})
out=Path(__file__).parent/'images'
def fig(h):return plt.subplots(figsize=(6.65,h))
def save(n):
 f=plt.gcf()
 for fmt in ('png','pdf','svg'):f.savefig(out/f'f{n}.{fmt}',dpi=410,facecolor='white')
 plt.close()
def legend(a,ncol,yy=-.28):
 a.legend(loc='upper center',bbox_to_anchor=(.5,yy),borderaxespad=0,ncol=ncol,columnspacing=1.8,handlelength=2.2,handletextpad=.6)
def grid(a,k='y'):
 a.set_axisbelow(True);a.grid(axis=k,linewidth=.48,color='#cecece')
dark='#202020';mid='#838383'
def lab(a,x,y,txt,size=9.0,weight='normal',ha='center',color=dark,**kw):
 a.text(x,y,txt,va='center',ha=ha,fontsize=size,weight=weight,color=color,**kw)
def arr(a,x,y,X,Y):
 a.annotate('',xy=(X,Y),xytext=(x,y),arrowprops=dict(arrowstyle='-|>',color=dark,lw=.85,shrinkA=0,shrinkB=1,mutation_scale=10))
def schematic(h):
 f,a=fig(h);f.subplots_adjust(left=.005,bottom=.01,right=.995,top=.99);a.set(xlim=(0,100),ylim=(0,100));a.axis('off');return a
a=schematic(2.52)
for i,(nm,*labels) in enumerate([
('Management','Updates balances\nand obligations','Issues shares or\nsells Bitcoin if\nauthorized','Applies eligible\nsettled cash to\nthe amount due'),
('Public record','Weekly period ends\non Sunday','Report released\non the next\nbanking day','Later reports\nreveal transactions\nand balances'),
('Analyst','Reads the latest\navailable report','Checks the next\n90 days at the\nFriday close','Opens a review\nor waits for the\nnext assessment')]):
 y=[83,50,17][i];lab(a,.4,y,nm,9.1,'bold','left')
 for j,v in enumerate(labels):
  xx=[34.3,60.4,86.5][j]
  a.add_patch(Rectangle((xx-11.2,y-14.1),22.4,28.2,fc=('#f0f0f0' if i==1 else 'white'),ec='#5c5c5c',lw=.7))
  lab(a,xx,y,v,8.85)
  if j<2:arr(a,xx+11.3,y,xx+14.8,y)
save(1)
a=schematic(2.00)
a.plot([2,98],[49,49],c=dark,lw=1)
for x,t,d in [(4,'Day 0','853,500 BTC\nreported'),(25,'Day 10','Sell\n4,000 BTC'),(47,'Day 21','Open a\nreview'),(70,'Day 48','Sell\n5,000 BTC'),(95,'Day 111','Review\nends')]:
 ha='center' if 4<x<95 else ('left' if x==4 else 'right')
 a.plot(x,49,'o',mfc='white' if x==47 else dark,mec=dark,ms=6)
 lab(a,x,61,t,9.25,'bold',ha);lab(a,x,32,d,9.15,ha=ha)
for start,end,y,st in [(4,70,91,'Trailing sales at day 48     9,000 BTC'),(47,95,8,'Forward sales after day 21     5,000 BTC')]:
 a.plot([start,start,end,end],[y-5 if y>50 else y+5,y,y,y-5 if y>50 else y+5],color=dark,lw=.85)
 lab(a,(start+end)/2,y,st,9.25,'bold',bbox=dict(fc='white',ec='none',pad=2.5))
save(2)
w=pd.read_csv(base/'S1/data/weekly.csv')
f,a=fig(2.94);f.subplots_adjust(left=.101,bottom=.29,right=.98,top=.954)
x=np.arange(len(w));g=w.cash_end_m/1000;r=w.reserve_end_m/1000
a.bar(x,g,.67,fc=dark,label='USD Cash')
a.bar(x,r,.67,bottom=g,fc='#dcdcdc',edgecolor='#555',lw=.48,label='USD Reserve')
a.set(ylim=(0,6.15),xlim=(-.6,10.6),ylabel='US$ billion',xticks=x,xticklabels=[pd.Timestamp(y).strftime('%b\n%d').replace('\n0','\n') for y in w.period_end],yticks=[0,1,2,3,4,5,6])
for j in [0,3,6,7,10]:lab(a,j,g[j]+.41,'$%.2f'%g[j],8.1,'bold')
a.axvline(6.5,color='#222',ls=(0,(2,2)),lw=1.0,ymax=.92)
lab(a,6.29,5.76,'Board authorizes transfer',8.9,'normal','right')
grid(a);legend(a,2,-.306);save(3)
f,a=fig(2.87);f.subplots_adjust(left=.112,bottom=.325,right=.978,top=.94)
q=data('timing_by_date',family='ordinary',day=[273,441,533,639]);x=np.arange(4)
for i,(k,l) in enumerate([('basic','Pooled cash'),('uses','Dated cash')]):
 u=q[q.model==k];v=100*u.timely/u['count'];xs=x+(i-.5)*.34
 a.bar(xs,v,.32,facecolor=('#d0d0d0' if not i else dark),edgecolor=dark,linewidth=.65,label=l)
 for xx,yy in zip(xs,v):lab(a,xx,yy+6.1,f'{yy:.1f}',8.9)
a.set(xticks=x,xticklabels=[pd.Timestamp(y).strftime('%b %d, %Y').replace(' 0',' ')+f'\n({z:,})' for y,z in zip(u.date,u['count'])],ylabel='Shortfalls warned (%)',yticks=np.arange(0,101,20),ylim=(0,111),xlim=(-.52,3.52))
grid(a);legend(a,2,-.32);save(4)
a=schematic(2.07)
for x,s in zip([28,54,83.4],['Sep 14, 2027','Sep 15, 2027','At the deadline']):lab(a,x,89,s,9.8,'bold')
a.axvline(54,0.03,.78,lw=.9,color=mid,ls=(0,(3,3)))
for i,y in enumerate([62,23]):
 lab(a,.8,y,['Next day','Two days'][i],9.4,'bold','left')
 lab(a,28,y,'Bitcoin sold',9.3)
 arr(a,37,y,43,y);arr(a,65,y,72,y)
 for xx,txt in [(54,('Cash arrives\nbefore payment' if not i else 'Payment due\nbefore receipt')),(84,('0 shortfalls' if not i else 'Receipt due Sep 16\n442 shortfalls'))]:
  lab(a,xx,y,txt,9.1,'bold' if xx>60 else 'normal',bbox=dict(fc='white',ec='none',pad=2.2))
save(5)


# Use percentages of all episodes within each rule.
p=ord0('policies',endpoint='sale',model='uses').set_index('policy').loc[['wait20','last_day','late_receipt','paced','restore','retire']]
f,a=fig(3.34); f.subplots_adjust(left=.315,right=.955,top=.99,bottom=.285)
t=np.arange(6);start=np.zeros(6)
for i,(num,txt,col) in enumerate([(p.before_first,'Before the first sale',dark),(p.timely-p.before_first,'Sales underway','#a5a5a5'),(p.missed,'No timely warning','#ffffff')]):
 frac=num.to_numpy()*100/p.events.to_numpy()
 a.barh(t,frac,height=.57,left=start,edgecolor='#212121',fc=col,lw=.7,label=txt,hatch='////' if i==2 else '')
 for j,(l,b,n) in enumerate(zip(start,frac,num)):
  if b>12.5:lab(a,l+b/2,j,f'{b:.1f}',8.8,'bold',color='white' if i==0 else '#111',bbox=dict(fc='white',ec='none',pad=.6) if i==2 else None)
 start+=frac
a.set(yticks=t,yticklabels=['Wait up to 20 sessions','Last day, one day to settle','Last day, two days to settle','Gradual plan with sales','Replenish the reserve','Repurchase STRC'],xlabel='Share of episodes under each policy (%)',xlim=(0,100),ylim=(5.58,-.53))
a.tick_params(axis='y',length=0)
a.legend(loc='upper center',bbox_to_anchor=(.307,-.283),borderaxespad=0,ncol=3,columnspacing=1.1,handlelength=1.6,handletextpad=.44,fontsize=8.8)
save(6)
# Paired intervals for leave-one-rule-out sensitivity.
families=['ordinary','cascade','dislocated','governance','regime']
names=['Ordinary','Rapid decline','Delayed access','Slower approvals','Regime changes']
u=data('decision_grid',delay=0,endpoint='sale').set_index('family').loc[families]
v=data('exclusion_intervals',endpoint='sale',omitted='wait20').set_index('family').loc[families]
f,a=fig(3.06);f.subplots_adjust(left=.202,right=.965,top=.886,bottom=.32)
a.axvline(0,c='black',lw=.85);grid(a,'x')
for i,(z,l,h,lab0) in enumerate([(u.loss_delta,u.lo,u.hi,'All 12 policies'),(v.difference,v.low,v.high,'Without the 20-session policy')]):
 a.errorbar(z,np.arange(5)+(i-.5)*.28,xerr=[z-l,h-z],color=dark,fmt=('o' if i==0 else 's'),mfc=('black' if i==0 else 'white'),ms=5,lw=1.15,capsize=2.55,label=lab0)
a.set(xlim=(-.35,.185),xticks=[-.3,-.2,-.1,0,.1],ylim=(4.6,-.6),yticks=np.arange(5),yticklabels=names,xlabel='Difference in mean loss per case, dated minus pooled')
lab(a,-.161,-1.02,'Lower loss with dated cash',8.8,'bold');lab(a,.093,-1.02,'Lower with pooled',8.8,'bold')
a.legend(loc='upper center',bbox_to_anchor=(.433,-.305),ncol=2,borderaxespad=0)
save(7)
# Loss at different weights, fixed cutoffs
f,axes=plt.subplots(1,2,figsize=(6.65,3.08),sharey=True);f.subplots_adjust(left=.088,right=.978,top=.866,bottom=.315,wspace=.16)
for i,(a,k) in enumerate(zip(axes,['pay','sale'])):
 w=ord0('costs',endpoint=k)
 for m,txt,cl,ls in [('basic','Pooled cash','#737373','--'),('uses','Dated cash',dark,'-'),('none','No review',dark,':')]:
  xx=w[(w.model==('basic' if m=='none' else m))&(w.weight<=10)]
  a.plot(xx.weight,xx.never if m=='none' else xx.loss,label=txt,color=cl,ls=ls,lw=1.75)
 a.set(xticks=[1,2,3,5,7.5,10],xticklabels=['1','2','3','5','7.5','10'],xlim=(.85,10.15),ylim=(0,5.9),yticks=np.arange(0,6,1))
 a.set_title(['Required payments','Bitcoin sales'][i],fontsize=10.2,weight='bold',pad=8)
 grid(a)
 a.axvline(5,lw=.68,color='0.52',zorder=0)
axes[0].set_ylabel('Mean loss per case')
f.text(.52,.145,'Cost of a missed event relative to a false alarm',ha='center',fontsize=9.6)
f.legend(*axes[0].get_legend_handles_labels(),loc='lower center',ncol=3,bbox_to_anchor=(.52,-.018))
save(8)


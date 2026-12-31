from load import *
import json
holder={}
def add(i,title,head,body,widths,note='',num=(),fs=10.05):
 holder[str(i)]=dict(caption=title,heads=head.split('|'),rows=body,width=widths,note=note,num=num,fs=fs)
def num(n,r=3):return f'{n:.{r}f}'.replace('-','−')
def pct(n):return f'{n*100:.1f}'
def ct(n):return f'{int(n):,}'
def med(n):return f'{n:,.0f}'
def rws(t):return [l.split('|') for l in t.strip().splitlines()]
t=pd.read_csv(base/'S1/data/terms.csv',dtype={'series':str}).sort_values('first_put')
r=[[a.first_put,a.series,a.maturity,f'{a.principal_usd/1e6:,.3f}',f'{100*a.rate:.3f}'] for a in t.itertuples()]
add('1','Contractual dates and claims on Strategy’s outstanding convertible notes.','First put|Notes|Maturity|Principal ($m)|Coupon (%)',r,[21,13,21,25,20],'Amounts are face values outstanding at September 30, 2026. The two series maturing in 2030 are distinguished by A and B. The last put lies beyond the study period but can enter an annual financing plan. Source is Strategy’s third-quarter Form 10-Q, Note 6 and Part I, Item 2.',[3,4])
names=['91-day plan','75% exercise','Annual plan','Gradual plan','Reserve transfer','Next-day settlement','Two-day settlement','Gradual plan with sales','Wait up to 20 sessions','Restore the reserve','Repurchase STRC','Two issuance channels']
explain=[
'Plan for full exercise. Issue common shares to cover principal entering the next 91 days.',
'Plan for three quarters of face value until final tenders are known.',
'Allow 365 days to issue enough common shares to cover all puts within the planning period.',
'Increase the target progressively over the year, planning for 75% exercise.',
'Allow a transfer of available reserve excess on the due date to cover a remaining principal shortfall.',
'Permit a Bitcoin sale for the nearest principal payment on the last banking day. Cash arrives the next banking day.',
'Make the same sale but allow two banking days for receipt of the proceeds.',
'Use the gradual plan with standing authority to sell Bitcoin for the balance after attempted issuance.',
'Use the annual plan. Allow up to 20 trading sessions to close a gap with shares before selling Bitcoin, or sell earlier if the deadline intervenes.',
'Sell Bitcoin at the first trading session of the month to replace eligible draws on the reserve.',
'Use Bitcoin sales to repurchase up to $100 million of STRC below $100 per share on each of the first five trading Fridays.',
'Offer STRC at $100 or more before issuing common stock. Allow three sessions for settlement and add the other debt payment in Appendix A.']
add(2,'Financing policies compared within each ordinary market.','Policy|Management decision',list(zip(names,explain)),[29,71],'Each variation starts from the 91-day plan unless it specifies another starting policy. The two plans with standing sale authority can fund future principal within the planning period. Sale authority for principal and the reserve transfer are hypothetical. STRC is Strategy’s variable rate perpetual preferred stock.',fs=10)
add(3,'Information used to decide whether to open a review.','Rule|Information available at the assessment date',rws("""Pooled cash|Bitcoin price, drawdown, recent return, time below $35,000, put dates and amounts, the annual financing calendar, reported sales, proceeds of common issuance, combined dollar balances, months of service covered, and the pooled cash gap.
Dated cash|Pooled variables plus separate balances, reserve floor and excess, 90-day gaps at zero, half, and full exercise and, at full exercise, the debt gap, first deficit date, issuance pace, Bitcoin equivalent, and 180- and 365-day gaps.
Extended public|All dated variables plus recent placement capacity under two settlement lags, gaps that cannot be covered by new placements in time, MSTR and STRC prices, recent issuance and repurchases, and the age of the market and company information."""),
[24,76],'The pooled and dated rules are the primary comparison. The extended model supplies the benchmark for hypothetical disclosures. MSTR is Strategy’s Class A common stock. All rules use information available by the relevant assessment date.')
families=['ordinary','cascade','dislocated','governance','regime','contingent']
flab=['Ordinary','Rapid decline','Delayed access','Slower approvals','Regime changes','New policy']
exp=[
'New draws under the development assumptions. Each market receives all 12 policies.',
'An additional Bitcoin decline of 50–80% over 2–10 days, slow recovery, and 150 days without placements after the decline.',
'A 50% shock reverses within 28 days. Common issuance remains closed for 150 days and preferred issuance is impaired separately.',
'Financing capacity varies independently of drawdowns. Conditional approvals take two days longer, settlement takes at least three days, and the STRC rate rises to 16% in February 2027.',
'A switching price process with jumps changes the relationship between Bitcoin, common stock, preferred stock, and access to financing.',
'A single new policy starts financing earlier after weak placement opportunities. It combines common and preferred issuance with delayed authority to sell Bitcoin.']
add(4,'Six designs for testing the two warning rules.','Design|Markets|Conditions in the independent tests',[[l,'3,000' if not i else '1,500',exp[i]] for i,l in enumerate(flab)],[23,13,64],'Market counts include all three replications. Each market is assessed under three release schedules. Only the final design uses a single financing policy.',[1])
pols=['near','late','year','ramp','release','last_day','late_receipt','paced','wait20','restore','retire','dual']
fin=data('financial',family='ordinary',day=722).set_index('policy').loc[pols]
rows=[[names[i],ct(x.stops),ct(x.preferred_omissions),ct(x.preferred_omissions_no_stop),num(x.median_common_issued/1e6,2),med(x.median_BTC_sold)] for i,x in enumerate(fin.itertuples())]
add(5,'Required payments, preferred distributions, and financing by policy in 3,000 ordinary markets.','Financing policy|Payment shortfalls|Preferred omissions|Omissions, no stop|Common shares (m)|BTC sold',rows,[29,13.75,14,14,15,14.25],'The first three numerical columns count cases. The third count identifies cases with at least one preferred omission that met all required payments. The last two columns are medians through December 7, 2028, or the first shortfall, whichever came earlier. Shares are new common shares.',[1,2,3,4,5],9.7)
op=ord0('performance').set_index(['endpoint','model'])
mains=[(e,k) for e in ['pay','sale'] for k in ['basic','uses']]
measures=[('Distinct events','events',ct),('Reviews opened','alerts',ct),('Timely warnings','timely',ct),('Events missed','missed',ct),('Late reviews','late',ct),('False alarms','false',ct),('Renewals','renew',ct),('Events warned (%)','recall',pct),('Timely reviews (%)','precision',pct),('Reviews per case','openings_per_case',num),('Mean loss per case','loss',num)]
rows=[[lbl]+[fn(op.at[key,field]) for key in mains] for lbl,field,fn in measures]
add(6,'Ordinary markets under the usual reporting schedule, 36,000 cases.','Measure|Payment, pooled|Payment, dated|Sale, pooled|Sale, dated',rows,[32,17,17,17,17],'Events warned divides timely warnings by distinct events. Timely reviews divides them by all reviews opened. Late reviews count as misses. Renewals are included in reviews opened. Loss is measured in units of the false alarm cost.',[1,2,3,4])
dg=data('decision_grid')
def ci(x):return f'{num(x[0])}  [{num(x[1])}, {num(x[2])}]'
rows=[]
for i,rr in enumerate(dg[(dg.family=='ordinary')&(dg.delay==0)].itertuples()):
 rows.append([['Payment shortfall','Large Bitcoin sale'][i],ci([rr.loss_delta,rr.lo,rr.hi]),ci([rr.equal_delta,rr.equal_lo,rr.equal_hi])])
add(7,'Differences in analyst loss per case in ordinary markets.','Event|Observed workloads|Equal expected workloads',rows,[26,36,38],'Entries give dated less pooled cash with paired 95% bootstrap intervals in brackets. Intervals measure variation across simulated markets conditional on the design and fitted rules.',[1,2])
rows=[]
for fam,l in zip(families,flab):
 d=dg[dg.family==fam].set_index(['endpoint','delay'])
 rows.append([l]+[num(d.loc[(e,j),'loss_delta'])+('†' if d.loc[(e,j),'status']!='pass' else '') for e in ['pay','sale'] for j in [0,7,14]])
results=base/'analysis/results'
budgets=pd.read_csv(results/'budgets.csv').set_index(['endpoint','model'])
waits=pd.read_csv(results/'waiting.csv').set_index(['endpoint','policy','model'])
intervals=pd.read_csv(results/'loss_intervals.csv').set_index(['design','endpoint','comparison','workload'])
timing=[]
for key,label in [('timely','Before the 1% threshold'),('before_first','Before the first sale'),('during','On or after the first sale'),('seven','At least 7 days before the first sale')]:
 vals=[]
 for model in ['basic','uses']:
  g=budgets.loc[('sale',model)]
  count=g.timely-g.before_first if key=='during' else g[key]
  vals.extend([ct(count),pct(count/g.events)])
 timing.append([label]+vals)
add(8,'Timing of warnings for 16,887 Bitcoin sales episodes in ordinary markets.', 'Review opened|Pooled (n)|Pooled (%)|Dated (n)|Dated (%)',timing,[40,15,15,15,15],
    'All rows require a review 7–90 days before sales reach 1% of holdings. The second and third rows divide those reviews according to the first sale contributing to the episode. The final row is a subset of the second. Percentages use all episodes as the denominator.',[1,2,3,4])
add(9,'Differences in analyst loss across designs and additional reporting delays.','Design|Pay, usual|Pay, +7|Pay, +14|Sale, usual|Sale, +7|Sale, +14',rows,[23,12.5,12.7,13.7,12.9,12.5,12.7],'Values are mean losses at observed workloads, dated less pooled. The added delays are calendar days. A dagger (†) marks a failure of the equal-workload requirement, including the test of direction within each replication. Policy exclusions are tested separately.',list(range(1,7)),9.7)
bm=data('benchmarks',family='ordinary').set_index(['endpoint','model'])
def compare(k,lab,access=False):
 r=[lab]
 for e in ['pay','sale']:
  u=bm.loc[(e,k)]
  r+=[pct(u.recall),num(u.loss)]
 return r
rows=[compare(k,x) for k,x in [('access','Extended public model'),('tag','Add settled cash for principal'),('mandate','Add authority to sell for principal'),('target','Add current financing target'),('receivable','Add pending share proceeds'),('internal','All fields and current internal data')]]
add(10,'Review performance with additional disclosures in ordinary markets at the usual reporting dates.','Information set|Payments warned (%)|Payment loss|Sales warned (%)|Sales loss',rows,[42,16,13,16,13],'Each of the four additions enters separately, starting from the extended public model. Percentages use distinct events as denominators. Lower mean loss per case is preferable.',[1,2,3,4],9.9)

ac=pd.read_csv(base/'S1/results/annual_claims.csv')
rows=[]
for i,x in enumerate(ac.iloc[:5].itertuples()):
 rows.append([x.item,ct(x.shares_or_usd_face),x.native,num(x.annual_rate*100,1),f'{x.annual_usd/1e6:,.3f}'])
rows += [['All preferred','', '', '', '1,265.088'],['Note interest','', '', '', '34.595'],['Annual total','', '', '', '1,299.682']]
add('A1','Annual service used to estimate the reserve minimum at the opening.','Claim|Shares|Unit|Rate (%)|Annual ($m)',rows,[22,21,18,16,23],'The stated amount is 100 units of the indicated currency per preferred share. STRE is denominated in euros. Interest uses the face amounts and coupons in Table 1. Totals use unrounded values. Other debt interest is excluded.',[1,3,4])
add('A2','From the last public balance to the estimated opening, US$ millions.','Entry|USD Reserve|USD Cash',[
['December 13 balance','3,680.000','847.400'],
['STRC due December 14–16','−11.352','0.000'],
['Interest due December 15','−9.000','0.000'],
['December 16 estimate','3,659.648','847.400'],
['Less estimated minimum','−1,299.682','0.000'],
['Above minimum or generally available','2,359.966','847.400']],[58,22,20],'The two balances in the last row have different permitted uses. Three decimals preserve the reconciliation of scheduled amounts. The reported opening reserve is rounded to the nearest $10 million.',[1,2])
add('B1','Selected alternatives under the ordinary design and usual reporting schedule.','Review rule|Payments warned (%)|Payment loss|Sales warned (%)|Sales loss',[compare(k,x) for k,x in [('none','Never open'),('all','Review at every opportunity, cap of three'),('always','Review at every opportunity, no cap'),('monitor','30 consecutive days below $35,000'),('put90','Put within 90 days'),('recent','Sale in the last 28 reported days'),('prim','Scenario discovery (PRIM)'),('basic','Pooled cash'),('uses','Dated cash')]], [40,16,13,17,14],'The uncapped alternative opens a new review at the first eligible assessment after expiry. All other active rules have the same limit of three reviews. Loss per case uses Eq. (2).', [1,2,3,4],9.85)
rb=data('robustness',family='ordinary',endpoint='sale',model='uses').set_index('definition')
rows=[]
for k,l in [('low05','0.5%, 90 days'),('sale','1%, 90 days'),('high2','2%, 90 days'),('high5','5%, 90 days'),('fixed','8,535 BTC, 90 days'),('sale180','1%, 180 days'),('sale365','1%, 365 days')]:
 x=rb.loc[k]
 rows.append([l,ct(x.eligible),ct(x.events),pct(x.recall),pct(x.precision)])
add('B2','Weekly sales assessments under alternative definitions in ordinary markets.','Gross sales threshold|Eligible dates|Positive windows|Detected (%)|Flags correct (%)',rows,[28,19,18,16,19],'Eligible dates are counted separately within each case. Detected is the percentage of positive forward windows flagged. Flags correct is the percentage of flagged windows followed by the specified volume. Thresholds for opening reviews remain fixed. These are overlapping windows, distinct from episode counts in Table 6.',[1,2,3,4])
projected=[]
for k,name in [('basic','Pooled cash'),('horizons','Pooled cash with projections'),('transferable','Reserve excess transferable'),('uses','Dated cash')]:
 u,v=[budgets.loc[(e,k)] for e in ['pay','sale']]
 projected.append([name,ct(u.alerts),num(u.coverage,1),num(u.loss),num(v.coverage,1),num(v.loss)])
add('C1','Financing projections and access to the reserve in 36,000 ordinary cases.',
    'Cash budget|Payment reviews|Payments warned (%)|Payment loss|Sales warned (%)|Sales loss',projected,[30,14,16,12,16,12],
    'Each rule has separate payment and sales thresholds. Coverage uses 20,067 shortfalls or 16,887 sales episodes. Loss per case uses observed review counts. Only the analyst’s budget changes across rows.',[1,2,3,4,5])
comparisons=[]
for w in [0,5,10,20]:
 g=[waits.loc[('sale','wait'+str(w),k)] for k in ['basic','uses']]
 effect=[intervals.loc[('twelve_'+str(w),'sale','basic',k),'delta'] for k in ['observed','equal']]
 comparisons.append([str(w),ct(g[0].events),ct(g[0].before_first),ct(g[1].before_first),pct(g[1].before_first/g[1].events),num(effect[0]),num(effect[1])])
add('C2','Waiting for common issuance before selling Bitcoin under the annual plan.',
    'Sessions|Sales episodes|Pooled before (n)|Dated before (n)|Dated before (%)|Loss gap, observed|Loss gap, equal',comparisons,[12,14,15,14,15,15,15],
    'Counts cover the annual plan in 3,000 markets. “Before” requires a timely warning preceding the first contributing sale. The last two columns give sales loss per case under dated cash less pooled cash across all 12 policies at observed and equal expected workloads. Only the waiting period in the annual plan with sale authority varies.',[0,1,2,3,4,5,6])
if __name__=='__main__':
 (Path(__file__).parent/'display.json').write_text(json.dumps(holder,ensure_ascii=False,indent=2)+'\n')
 out=Path(__file__).resolve().parent/'table_data';out.mkdir(exist_ok=True)
 for i,x in holder.items():
  assert len(x['heads'])==len(x['width']) and all(len(r)==len(x['width']) for r in x['rows'])
  pd.DataFrame(x['rows'],columns=x['heads']).to_csv(out/f'Table-{i}.csv',index=False,encoding='utf-8-sig')
 (out/'captions.txt').write_text(''.join(f"Table {i}. {x['caption']}\n{x['note']}\n\n" for i,x in holder.items()))


"""As-of cash budgets, public information sets, separate simulation outcomes and episode dates."""
from design import *
# Nominal service from day 0. Future schedules hold the latest share proxy, 12% rate,
# euro FX and latest snapshot floor fixed over each planning window. USD millions.
def budget_schedule():
    # Extend the investor's calendar through a full year after the last review.
    k=int(DATES[-1])+365
    d0=np.zeros(k+1); unit=np.zeros(k+1); cp=np.zeros(k+1); retired=np.zeros(k+1)
    for t in range(1,T+1):
        d0[t]=FIX[t].sum()/M
        for rec,z,days_in_month in STRC_RECORDS.get(t,[]):
            unit[t]+=(z/100 if z else 1/days_in_month)/1e6
    for i in range(T-5,k):
        day=START2+timedelta(days=i)
        t=dayof(advance(day,1,B))
        if T<t<=k:
            den=calendar.monthrange(day.year,day.month)[1]
            unit[t]+=1/den/1e6
            d0[t]+=sum(float(ANNUAL[a]) for a in ['STRF','STRK','STRD'])/12/den/1e6
    for i in range(T-1,k+1):
        day=START2+timedelta(days=i)
        if day.month%3==0 and day.day==calendar.monthrange(day.year,day.month)[1]:
            t=dayof(following(day,'STRE_PAY'))
            if T<t<=k:d0[t]+=float(ANNUAL['STRE'])/4e6
    for row in C['notes']:
        sec=row['series']
        for yr in (2027,2028,2029):
            for j in ['1','2']:
                day=date.fromisoformat(str(yr)+'-'+row['semiannual_month_day_'+j])
                t=dayof(following(day,B))
                if 0<t<=k and day<=date.fromisoformat(row['maturity']):
                    v=float(INTER[sec])*FACES[sec]/(M*2)
                    cp[t]+=v
                    if sec=='2028' and t>PUT:retired[t]+=v
    return tuple(np.cumsum(x) for x in (d0,unit,cp,retired))
DIV,UNIT,CP,RET=budget_schedule()
# A calendar vector for the net placements that could have settled by each date after a review.
@lru_cache(None)
def sessions(d,r,lag):
    placed=np.zeros(d+91-r)
    for i in range(d+1,d+90):
        if opens[i]:
            due=step(i,lag,EQ)
            if due<=d+90:placed[due-r]=1
    return placed[1:].cumsum()
def payment(u,r,frac,first):
    # USD millions. first is PUBLIC first-put exercise, only used when already in the report.
    v=np.zeros_like(first,dtype=float)
    for j,t in enumerate(DAYS):
        if r<t<=u:
            v+=frac*FACES_LIST[j]/M
            if j==3:v+=(1-(first if r>=PUT else frac))*1010
    return v
def cash_budget(d,r,cash,res,shares,first,pace,legalroom):
    # For a fixed floor, use reserve excess in due-date order, apply each general dollar once.
    # The minimum single upfront cash injection is the maximum positive cumulative deficit.
    # No management choices or future realized tender fractions enter the projection.
    d=int(d); r=int(r)
    excess=pos(res-(F0/1e6+(shares-N0)*12/1e6-first*6.3125))
    def amount(u,frac=1.):
        assert u<len(CP)
        par=payment(u,r,frac,first)
        cp=CP[u]-CP[r]-(RET[u]-RET[r])*(first if r>=PUT else frac)
        div=DIV[u]-DIV[r]+shares*(UNIT[u]-UNIT[r])
        return par,cp,div
    par,cp,div=amount(d+90)
    hard=pos(par+pos(cp-excess)-cash)
    full=pos(par+pos(cp+div-excess)-cash)
    pooled=pos(par+cp+div-cash-res)
    def endgap(u,f):
        a,b,c=amount(u,f)
        return pos(a+pos(b+c-excess)-cash)
    half=endgap(d+90,.5)
    no=endgap(d+90,0.)
    a1,a3=sessions(d,r,1),sessions(d,r,3)
    speed=np.zeros_like(full); unplaceable=np.zeros_like(full)
    recent=np.zeros_like(full); slow=np.zeros_like(full)
    onset=np.full_like(full,91.)
    # Only paths with positive terminal deficit can need a top-up when receipts are disallowed.
    sel=np.flatnonzero(full>1.e-8)
    if sel.size:
        z=sel
        ixr=np.arange(r+1,d+91)
        par_grid=np.zeros((len(ixr),len(z)))
        for j,t in enumerate(DAYS):
            if r<t<=d+90:
                par_grid[t-r-1:]+=FACES_LIST[j]/M
                if j==3:par_grid[t-r-1:]+=1010*(1-first[z]) if r>=PUT else 0
        svc=(CP[ixr]-CP[r]+DIV[ixr]-DIV[r])[:,None]-(RET[ixr]-RET[r])[:,None]*(first[z] if r>=PUT else 1)
        svc=svc+(UNIT[ixr]-UNIT[r])[:,None]*shares[z]
        unmet=pos(par_grid+pos(svc-excess[z])-cash[z])
        assert np.max(abs(unmet[-1]-full[z]))<1e-5
        onset[z]=np.maximum(0,ixr[np.argmax(unmet>1e-8,axis=0)]-d)
        unplaceable[z]=np.max(unmet[a1==0],axis=0)
        speed[z]=np.max(unmet[a1>0]/a1[a1>0,None],axis=0)
        recent[z]=pos(unmet-np.minimum(legalroom[z],a1[:,None]*pace[z])).max(axis=0)
        slow[z]=pos(unmet-np.minimum(legalroom[z],a3[:,None]*pace[z])).max(axis=0)
    return dict(pooled_gap=pooled,first_due=onset,hard_gap=hard,service_gap=full,
           gap50=half,gap0=no,gap180=endgap(d+180,1),gap365=endgap(d+365,1),
           pace_gap=recent,slow_gap=slow,need_per_session=speed,too_late=unplaceable,
           usable_excess=excess,face90=par)
def control_budget():
    # Opening uses the public December 13 reserve less the known bridge. Units in USD millions.
    a=lambda y:np.array([y],float)
    return cash_budget(0,0,a(A0/1e6),a(R/1e6),a(N0),a(0),a(0),a(17035.326))
def public_features(p,v,lag=0):
    n=len(p['ids']);out=[];q=v['q']
    cols=v['cum'];det=v['detail']
    z=v['flow']['sale'].cumsum(axis=0)
    pr=p['b']; high=np.maximum.accumulate(pr,axis=0)
    count=(pr<35000).cumsum(axis=0)
    peak=np.maximum.accumulate(np.where(pr>=35000,np.arange(T+1)[:,None]+1,0),axis=0)
    def constant(val):return np.full(n,val,dtype=float)
    def stock(k,t,pre=0,scale=1.):
        return cols[k][t]/scale if t>0 else constant(pre)
    # Four filed periods prior to the cut. No retroactive security or sale data.
    hist=C['weeks'][-4:]
    def flow(k,t,field,scale=M):
        sim=(cols[k][max(0,t)]-cols[k][max(t-28,0)])/scale
        before=sum(float(x[field]) for x in hist if ix(x['period_end'])>t-28)
        return before+sim
    for d in DATES:
        t,pub=vintage(lag)[d]
        r=max(0,t)
        m=prev_open(d)
        cash=stock('cash',t,A0/1e6,M)
        reported=stock('res',t,R0/1e6,M)
        res=stock('res',t,R/1e6,M)
        shares=stock('strc',t,N0)
        # A settled tender amount becomes observable only after its period is released.
        if t>=PUT:first=p['tenders'][0] if q.actual<0 else constant(q.actual)
        else:first=constant(0)
        pace=flow('common_net',t,'mstr_net_m')/20
        issued=stock('common_net',t,0,M)
        budget=cash_budget(d,r,cash,res,shares,first,pace,pos(float(initial['common_atm_room_m'])*.99-issued))
        nextdate=next(u for u in DAYS if u>d)
        # Calendar indicator shared by all policies. No knowledge of the private target.
        annual=min([u-365-d for u in DAYS if u-365>d]+[366])
        hold=q.initial_btc-z[r]
        # Keep the reported balance. Only the divisor in three features needs a finite limit.
        assert np.all(hold>=0)
        divisor=np.where(hold>0,hold,1.e-8)
        for j in np.flatnonzero(hold==0):
            print('ZERO',q.name,int(p['ids'][j]),int(lag),mark_time(d),int(v['stop'][j]==0 or v['stop'][j]>d),flush=True)
        issue=flow('common',t,'mstr_shares',1)/1e6
        buys=flow('repurchase',t,'strc_cost_m')
        latest=stock('common_net',t,float(initial['mstr_net_m']),M)-stock('common_net',t-7,0,M)
        # Standalone disclosures use the latest release or an opening hypothetical.
        # The internal state can see settled and pending entries to the exact review.
        annual_cost=F0/1e6+(shares-N0)*12/1e6-first*6.3125
        aa=dict(price=pr[d],drawdown=1-pr[d]/high[d],
            rtn30=np.log(pr[d]/pr[max(d-30,0)]),run35=d+1-peak[d],cum35=count[d],
            low30=(count[d]-(count[d-30] if d>=30 else 0)),days_to_put=constant(nextdate-d),
            due90=constant(int(nextdate-d<=90)),annual_entry=constant(annual),
            gross_cash=cash+reported,runway=(cash+reported)*12/np.maximum(1,annual_cost),
            net28=pace*20,reported_sales28=(z[r]-z[max(t-28,0)])/divisor*100,
            sales7=(z[r]-z[max(t-7,0)])/divisor*100,
            stale=constant(d-t),security_lag=constant(d-m),reported_cash=cash,reported_reserve=reported,
            floor=annual_cost,gap_coins=budget['service_gap']*1.e6/(pr[d]*.999*divisor)*100,
            strc_discount=100-p['p'][m],mstr=p['s'][m],net7=latest,
            shares28=issue,repurchase28=buys,preferred28=(det['settled_pref_net'][r]-det['settled_pref_net'][max(t-28,0)])/M,
            btc_disclosed=hold,weekend_age=constant(d-pub),
            # Each field below the line is EXCLUDED from public information.
            tag=stock('principal_only',t,0,M),mandate=det['permitted'][r].astype(float),
            target=det['actual_target'][r]/M,
            receivable=det['issue_pending'][r]/M,
            internal_need=pos((det['actual_target'][d]-cols['cash'][d]-cols['principal_only'][d]-det['issue_pending'][d])/M),
            internal_authority=det['permitted'][d].astype(float),internal_pending=cols['pending'][d]/M,
            internal_cash=(cols['cash'][d]+cols['principal_only'][d])/M)
        aa.update(budget)
        out.append(aa)
    return {k:np.stack([a[k] for a in out],axis=1).astype('float32') for k in out[0]}
def outcomes(v,lag=0):
    sales=v['flow']['sale'];n=sales.shape[1]
    z=np.cumsum(sales,axis=0)
    stop=v['stop']
    code=v['code']
    obs=np.array([max(0,vintage(lag)[d][0]) for d in range(T+1)])
    den=v['q'].initial_btc-z[obs]
    # A percentage of empty holdings cannot identify a new gross sale.
    assert np.all(den>=0)
    base=den[DATES]
    target=z[DATES]+.01*base
    end=DATES+90
    live=(stop==0)|(stop>DATES[:,None])
    a=z[end]-z[DATES]
    hits=(base>0)&(a>=.01*base)&live
    fail=live&(stop>0)&(stop<=end[:,None])
    lo=np.broadcast_to(DATES[:,None]+1,a.shape).copy()
    hi=np.broadcast_to(end[:,None]+1,a.shape).copy()
    for _ in range(7):
        mid=(lo+hi)//2
        below=z[np.minimum(T,mid),np.arange(n)]<target
        lo=np.where(below,mid+1,lo);hi=np.where(below,hi,mid)
    lead=np.where(hits,lo-DATES[:,None],0)
    assert lead.max()<=90
    # Independent trailing-window episodes. Ninety continuous below-threshold days re-arm.
    run=np.full(n,90);count=np.zeros(n,int)
    evt=np.full((n,9),-1,np.int16)
    first=evt.copy()
    nxt=np.minimum.accumulate(np.where(sales>0,np.arange(T+1)[:,None],T+1)[::-1],axis=0)[::-1]
    for d in range(1,T+1):
        b=max(d-90,0)
        above=(den[b]>0)&(z[d]-z[b]>=.01*den[b])&((stop==0)|(stop>d))
        new=above&(run>=90)
        ix=np.flatnonzero(new)
        if len(ix):
            evt[ix,count[ix]]=d;first[ix,count[ix]]=nxt[b+1,ix];count[ix]+=1
        run=np.where(above,0,run+1)
    # Event arrays retain early episodes and truncated observation. -1 denotes no episode.
    extras=dict(low05=(base>0)&(a>=.005*base)&live,high2=(base>0)&(a>=.02*base)&live,high5=(base>0)&(a>=.05*base)&live,
                fixed=(a>=.01*H)&live,omission=(v['cum']['omitted'][end]>v['cum']['omitted'][DATES])&live)
    for h in [180,365]:
        ok=(DATES+h<=T)[:,None]
        extras['eligible'+str(h)]=live&ok
        extras['sale'+str(h)]=live&ok&(base>0)&((z[np.minimum(T,DATES+h)]-z[DATES])>=.01*base)
        extras['pay'+str(h)]=live&ok&(stop>0)&(stop<=DATES[:,None]+h)
    label=dict(live=live.T,sale=hits.T,pay=fail.T,lead=lead.T.astype('int16'),stop=stop.astype('int16'),
             code=code.astype('int8'),evt=evt,first=first,observed=a.T.astype('float32'),
             **{k:v.T for k,v in extras.items()})
    # Next episode within each alert period and remaining share of trailing quantity.
    r=np.zeros((n,len(DATES)),np.int16); f=r.copy(); unsold=np.zeros_like(r,dtype='float32')
    for j in range(count.max(initial=0)):
        e=evt[:,j]
        ii,kk=np.where((e[:,None]>DATES)&(e[:,None]<=DATES+90))
        assert not np.any(r[ii,kk])
        r[ii,kk]=e[ii]-DATES[kk];f[ii,kk]=first[ii,j]-DATES[kk]
        anchors=np.maximum(0,e[ii]-90)
        unsold[ii,kk]=np.clip(1-(z[DATES[kk],ii]-z[anchors,ii])/(.01*den[anchors,ii]),0,1)
    label.update(episode_lead=r,first_lead=f,unsold=unsold)
    return label


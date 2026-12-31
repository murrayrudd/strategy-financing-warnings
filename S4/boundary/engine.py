"""Daily development engine. Dollar stocks/flows in integer cents. See README for scenario boundaries."""
from markets import *
from dataclasses import dataclass,asdict,replace
import calendar
from collections import defaultdict
from decimal import Decimal as D
from ledger import money
M=100_000_000  # cents in USD 1m
def cents(x):
    return np.floor(np.asarray(x)*100.+.50000001).astype(np.int64)
def fixed(x):
    return int(money(x)*100)
def rate100(v):
    return np.floor(v+.50000001).astype(np.int64)
def pos(v):
    return np.maximum(0,v)
def minimum(*values):
    a=values[0]
    for b in values[1:]:a=np.minimum(a,b)
    return a
def dayof(d):
    return (d-START2).days
# Date/record basis for future assumed claims. The frozen Step 1 controls aggregate
# fractional cents separately per class and payment day after the announced period.
PREF=['STRF','STRC','STRE','STRK','STRD']
FACES={r['series']:fixed(r['principal_usd']) for r in C['notes']}
FACES_LIST=[FACES['2028'],FACES['2030B'],FACES['2029'],FACES['2030A']+FACES['2031'],FACES['2032']]
INTER={r['series']:D(r['rate']) for r in C['notes']}
ANNUAL={r['item']:r['annual_usd'] for r in C['items']}
ANN_C=fixed(ANNUAL['STRC'])
def schedule():
    fixed_div=defaultdict(lambda:D(0))
    strc=defaultdict(list)
    for r in C['claims']:
        t=ix(r['payment_date'])
        if t<=0:continue
        k=r['ticker']
        if k=='STRC':strc[t].append((ix(r['record_date']),int(D(r['dps'])*100),1))
        else:fixed_div[t,k]+=D(r['usd_proxy'])
    for t in range(ix('2027-02-01'),T):
        d=days[t]
        pay=step(t,1)
        denom=calendar.monthrange(d.year,d.month)[1]
        for k in ('STRF','STRK','STRD'):
            fixed_div[pay,k]+=D(ANNUAL[k])/12/denom
        strc[pay].append((t,0,denom))
    for year in [2027,2028]:
        for month in [3,6,9,12]:
            d=date(year,month,calendar.monthrange(year,month)[1])
            pay=dayof(following(d,'STRE_PAY'))
            if pay<=T:fixed_div[pay,'STRE']+=D(ANNUAL['STRE'])/4
    fixed_pay=np.array([[fixed(fixed_div[d,k]) for k in PREF] for d in range(T+1)],dtype='int64')
    cp=defaultdict(list)
    for row in C['notes']:
        if not D(row['rate']):continue
        for yr in [2027,2028]:
            for suffix in ['1','2']:
                day=dayof(following(date.fromisoformat(str(yr)+'-'+row['semiannual_month_day_'+suffix]),B))
                if day<=T:cp[day].append(row['series'])
    return fixed_pay,strc,cp
FIX,STRC_RECORDS,COUPONS=schedule()
# Public filings are proxies. A Sunday end becomes visible the following NY banking morning,
# with optional additional calendar delay, then rolled forward. Tape closes are direct observations.
@lru_cache(maxsize=16)
def vintage(lag=0):
    periods=[(-3,-2)]
    for d in range(1,T+1):
        if days[d].weekday()==6:
            r=dayof(following(days[d+1+lag],B))
            periods.append((d,r))
    return {d:max((p,r) for p,r in periods if r<=d) for d in range(T+1)}
REVIEWS=[0]+[i for i in range(1,T+1) if days[i].weekday()==4]
def mark_time(t):return str(START2+timedelta(days=int(t)))
def prev_open(t):
    while not opens[t]:t-=1
    return t
def security_close(series,t):return series[prev_open(t)]
@dataclass(frozen=True)
class Rule:
    name:str
    look:int=91
    gradual:bool=False
    forecast:float=1.
    actual:float=1.  # negative value selects inherited exercise draw, never known to agents before revision
    reveal:int=1  # first tradable business day with final tenders
    board:str='none' # no new permission, transfer, BTC
    lead:int=5 # NY banking days before each put, -1 means open mandate
    delay:int=0 # NY banking days after request
    equity:int=1
    coin:int=1
    access:str='normal'
    channel:str='common' # none, common, dual, preferred
    monthly:bool=False
    block:bool=False
    withhold:float=0.
    spend:float=0. # annual operating outflow USD, ACT/365
    rate:int=12
    repurchase:str='none'
    refill:bool=False
    line:float=0.
    holdback:float=0. # cash buffer on gross BTC sales, additional to 0.1% cost
    drag:float=0. # alternative price response of MSTR
    initial_btc:float=H
    cap_m:float=55.
    wait:int=0 # equity sessions allowed to work off residual before BTC action
    ops_buffer:bool=False
    one_time:bool=False
    first_only:bool=False
    avoid_late:bool=False
    pooled:bool=False
    dated_debt:bool=False

def approval(q,due):
    return 1 if q.lead==-1 else step(step(due,-q.lead),q.delay)
def planned(q,d,i,known,paid_initial,available0):
    # TARGET is the amount to have on hand, never a permission. Allocate starting funds once.
    # Size the committed gap in dollars before phasing it. The first put is already in a
    # 365d window at the cutoff so phase its shortfall from the first simulated session.
    desired=0
    credit=pos(available0-paid_initial)
    for j in range(i,len(DAYS)):
        due=DAYS[j]
        if due-d>q.look or (q.first_only and i==0 and j>0):break
        face=FACES_LIST[j]
        amount=rate100(face*known[j])
        if j==3:amount=amount+FACES_LIST[0]-rate100(FACES_LIST[0]*known[0])
        base=np.minimum(amount,credit)
        credit=credit-base
        entry=max(1,due-q.look)
        weight=1. if not q.gradual else min(1.,(d-entry+1)/max(1,due-20-entry+1))
        desired=desired+base+rate100((amount-base)*weight)
    return desired
def run(tape,q,end=T,trace=False):
    assert q.coin>=1 and q.equity>=1 and q.delay>=0 and q.holdback<.999
    n=len(tape['ids'])
    def zeros():return np.zeros(n,dtype=np.int64)
    def const(x):return np.full(n,x,dtype=np.int64)
    def matrix(dtype=np.int64):return np.zeros((end+1,n),dtype=dtype)
    cash=const(fixed(A0-q.withhold))
    a0=cash.copy()
    assert a0.min()>=0
    res=const(fixed(R))
    if q.pooled:
        cash+=res
        res[:]=0
        a0=cash.copy()
    tagged=zeros()
    room=const(fixed(D(initial['common_atm_room_m'])*D(1e6)))
    pref_room=const(fixed(D(next(r['dec13_atm_room_m'] for r in C['p'] if r['ticker']=='STRC'))*D(1e6)))
    bb_room=const(fixed(D(initial['preferred_room_m'])*D(1e6)))
    cshares=const(N0)
    record=matrix()
    record[0]=N0
    floor=const(fixed(F0))
    alive=np.ones(n,dtype=bool)
    stop=zeros()
    code=zeros()
    missed=zeros()
    missed_by=np.zeros((5,n),np.int64)
    live_gap=zeros()
    paid0=zeros()
    outstanding={k:const(v) for k,v in FACES.items()}
    known=[q.forecast]*5
    exercise=tape['actual'] if q.actual<0 else q.actual
    realized=tape.get("tenders",[exercise]*4) if q.actual<0 else [exercise]*4
    review={step(dd,-q.reveal):j for j,dd in enumerate(DAYS[:4])}
    # Proceeds become eligible only upon settlement. No cross-use of BTC tags.
    by_due=defaultdict(list)
    contracted=zeros()
    pending_btc=zeros()
    control=cash+res
    draws=zeros()
    debt=zeros()
    owed=zeros()
    issued=zeros()
    issued_pref=zeros()
    retired=zeros()
    paid_principal=zeros()
    int_annual=const(fixed(F0)-ANN_C)
    totals={k:zeros() for k in ('gross_cash','net_cash','gross_pref','release','paid_div','paid_interest','paid_ops','repurchases','proceeds','btc_net','received','principal_pending','tax_buffer')}
    flows={k:matrix(float) for k in ('sale','buyback_sale','restore_sale')}
    cum={k:matrix() for k in ('cash','res','common','common_net','strc','floor','gross','released','dividend','pending','omitted','principal_only','loan','stops','repurchase','pref_issued')}
    snapshots={}
    detail={k:matrix() for k in ['actual_target','issue_pending','settled_pref_net','permitted']}
    def capture(d):
        for k,v in zip(cum,(cash,res,issued,totals['net_cash'],cshares,floor,totals['proceeds'],totals['release'],totals['paid_div'],contracted+pending_btc,missed,tagged,debt,stop,totals['repurchases'],issued_pref)):
            cum[k][d]=v
        record[d]=cshares
        detail['issue_pending'][d]=contracted
        detail['settled_pref_net'][d]=totals['gross_pref'] # gross placement flow. No assumed receipt.
        if d==0 or day.weekday() in (4,6):
            j=sum(d>=u for u in DAYS)
            detail['actual_target'][d]=planned(q,max(d,1),j,known,paid0,a0)
            detail['permitted'][d]=int(q.board=='btc' and (q.lead==-1 or d>=approvals[j]) and (not q.one_time or j==0))
        if d in [90,180,PUT,365,U,V,W,end]:
            snapshots[d]={k:v.copy() for k,v in totals.items()}
            snapshots[d].update(gap=live_gap.copy(),stop=stop.copy(),code=code.copy(),missed=missed.copy(),
                        shares=issued.copy(),strc=cshares.copy(),debt=debt.copy(),cash=cash.copy(),reserve=res.copy(),
                        floor=floor.copy(),principal=paid_principal.copy(),tag=tagged.copy(),retired=retired.copy(),
                        pending=contracted+pending_btc,unpaid_pref=missed_by.copy(),notes=sum(outstanding.values()))
    sold=np.zeros(n)
    def halt(loss,reason):
        f=(loss>0)&alive
        stop[f]=d
        code[f]=reason
        live_gap[f]=loss[f]
        alive[f]=False
    def pay(v,kind,sub=0):
        nonlocal cash,res,draws,tagged,control,missed,paid_principal
        v=alive*v
        tv=np.minimum(tagged,v) if kind=='principal' else 0
        if kind=='principal':tagged-=tv
        use=np.minimum(pos(res-floor),v) if kind in ('div','interest') else 0
        other=np.minimum(v-tv-use,cash)
        res-=use
        draws+=use
        cash-=other
        loss=v-tv-use-other
        control-=v-loss
        if kind=='principal':paid_principal+=v-loss
        else:totals['paid_'+kind]+=v-loss
        if kind=='div':
            missed+=loss
            missed_by[sub]+=loss
        else:halt(loss,{'interest':1,'ops':2,'principal':3}[kind])
    def sale(need,label):
        nonlocal sold,pending_btc
        net_factor=.999-q.holdback
        px=tape['b'][d]
        cap=np.floor(np.minimum(100000.,pos(q.initial_btc-sold))*px*100*net_factor).astype(np.int64)
        need=minimum(need,cap)*alive
        gross=rate100(need/net_factor)
        coins=gross/(100*px)
        # Step 4 numerical correction. Enforce both physical limits at delivery.
        limit=np.minimum(100000.,pos(q.initial_btc-sold))
        clip=coins>limit
        if clip.any():
            for j in np.flatnonzero(clip):
                print('CLIP',q.name,int(tape['ids'][j]),mark_time(d),
                      float(coins[j]-limit[j]),float((coins[j]-limit[j])*px[j]*100),flush=True)
            coins=np.minimum(coins,limit)
            assert np.array_equal(rate100(coins[clip]*100*px[clip]),gross[clip])
        sold+=coins
        flows['sale'][d]+=coins
        if label!='principal':flows[label+'_sale'][d]+=coins
        totals['proceeds']+=gross
        totals['btc_net']+=need
        totals['tax_buffer']+=rate100(gross*q.holdback)
        if label=='principal':totals['principal_pending']+=need
        due=step(d,q.coin,B)
        pending_btc+=need
        by_due[due].append((label,need,None))
        return need
    def place(needed,preferred=False):
        nonlocal room,pref_room,issued,issued_pref,contracted
        key='pref' if preferred else 'cash'
        amount=20 if preferred else (1100 if q.block else q.cap_m)
        if preferred:
            price=tape['p'][d]
            limit=pref_room
            gross_cap=rate100(amount*M*k_pref)*(price>=100)
        else:
            price=tape['s'][d]*(tape['b'][d]/BTC)**q.drag
            limit=room
            gross_cap=rate100(amount*M*k)
        px=np.maximum(1,cents(price))
        # Whole shares. Round the funding request up to cover any remaining cent.
        units=np.minimum(minimum(gross_cap,limit)//px,np.ceil(needed/.99/px).astype(np.int64))*alive
        gross=units*px
        net=gross-rate100(.01*gross)
        due=step(d,q.equity,EQ)
        by_due[due].append((key,net,units))
        contracted+=net
        if preferred:
            pref_room-=gross
            issued_pref+=units
        else:
            room-=gross
            issued+=units
        totals['gross_'+key]+=gross
        if not preferred:totals['net_cash']+=net
        return net
    i=0
    approvals=[approval(q,dd) for dd in DAYS[:4]]+[1 if q.lead==-1 else Z-q.lead+q.delay]
    first_open=True
    capture(0)
    bb_no=0
    buy_due=defaultdict(list)
    streak=zeros()
    for d in range(1,end+1):
        day=days[d]
        if d in review:known[review[d]]=realized[review[d]]
        # 08:00 settlements, including equity delivery and retirement. Buyback quantity locked at trade.
        for label,val,units in by_due.pop(d,[]):
            v=val*alive
            if label in ('pref','cash'):
                contracted-=v
                cash+=v
                if label=='pref':cshares+=units*alive
            else:
                pending_btc-=v
                if label=='principal':
                    tagged+=v
                    totals['principal_pending']-=v
                elif label=='restore':res+=v
                elif label=='buyback':pass   # simultaneous DVP below
            totals['received']+=v
            control+=v
            if label=='buyback':
                # Paired delivery occurs below as a separate matched payable.
                cash+=v
        if d in buy_due:
            for value,units in buy_due.pop(d):
                value=value*alive
                assert np.all(cash>=value)
                cash-=value
                control-=value
                cshares-=units*alive
                retired+=units*alive
                totals['repurchases']+=value
        r=12 if day<date(2027,2,1) else q.rate
        floor=np.where(alive,int_annual+cshares*r*100+rate100(debt*.12),floor)
        if q.line>0:
            owed+=debt*alive
            if bank[d] and days[step(d,1)].month!=day.month:
                pay(rate100(owed*.12/365),'interest')
                owed*=~alive
        # 09:00 service. Holders of the notes still outstanding receive today's coupon first.
        for series in COUPONS[d]:
            pay(rate100(outstanding[series]*float(INTER[series])/2),'interest')
        if d in STRC_RECORDS or FIX[d].any():
            for j,z in enumerate(FIX[d]):
                if j==1 and d in STRC_RECORDS:
                    x=0
                    for tr,dps,denom in STRC_RECORDS[d]:
                        if dps:x=x+record[tr]*dps
                        else:x=x+record[tr]*q.rate*100/(12*denom)
                    pay(rate100(x),'div',j)
                elif z:pay(z,'div',j)
        if q.spend:pay(fixed(q.spend/365),'ops')
        if q.dated_debt and day==date(2027,6,30):pay(fixed(39.894e6),'ops')
        if d==DAYS[i]:
            exercise=realized[i]
            t=rate100(FACES_LIST[i]*exercise)+zeros()
            if i==3:t+=outstanding['2028']
            short=pos(t-cash-tagged)*alive
            if q.board=='transfer' and d>=approvals[i] and (not q.one_time or i==0):
                adj=np.minimum(short,pos(res-floor))
                res-=adj
                cash+=adj
                totals['release']+=adj
            if q.line:
                draw=np.minimum(pos(t-cash-tagged),pos(fixed(q.line)-debt))*alive
                debt+=draw
                control+=draw
                cash+=draw
            pay(t,'principal')
            paid0+=t*alive
            for series in (['2028'],['2030B'],['2029'],['2030A','2031','2028'])[i]:
                amt=outstanding[series].copy() if i==3 and series=='2028' else rate100(FACES[series]*exercise)
                outstanding[series]-=amt*alive
                int_annual-=rate100(amt*float(INTER[series]))*alive
            floor=np.where(alive,int_annual+cshares*r*100+rate100(debt*.12),floor)
            i+=1
        if opens[d]:
            first_open=days[prev_open(d-1)].month!=day.month or d==1
            k=tape['k'][d]
            if q.access=='closed':k=0.
            elif q.access=='independent':k=tape['cap']
            elif q.access=='prior':k=tape['cap']*(not(PUT-182<=d<PUT-91))
            elif q.access=='into':k=tape['cap']*(not(PUT-91<=d<PUT))
            elif q.access=='after':k=tape['cap']*(not(PUT<=d<PUT+91))
            elif q.access=='late':k=tape['cap']*(not(PUT-90<=d<PUT+1))
            elif q.access=='through':k=tape['cap']*(not(PUT-45<=d<PUT+46))
            elif q.access=='last':k=tape['cap']*(d>=step(PUT,-1))
            elif q.access=='normal' or q.access in ('pref_only','common_only'):pass
            else:raise ValueError(q.access)
            k_pref=tape['cap'] if q.access=='pref_only' else (0. if q.access=='common_only' else k)
            if 'kp' in tape and q.access=='normal':k_pref=tape['kp'][d]
            if q.access=='pref_only':k=0.
            # Five Friday orders. Price and shares locked now. No reinvestment in BTC.
            if q.repurchase!='none' and day.weekday()==4 and bb_no<5:
                bb_no+=1
                px=cents(tape['p'][d])
                num=minimum(100*M,bb_room)//px*(px<10000)*alive*(missed==0)
                if q.repurchase=='cash':num=np.minimum(num,cash//px)
                val=num*px
                bb_room-=val
                if q.repurchase=='btc':
                    net=sale(val,'buyback')
                    assert np.array_equal(net,val)
                    buy_due[step(d,q.coin,B)].append((val,num))
                else:
                    assert q.repurchase=='cash'
                    cash-=val
                    control-=val
                    totals['repurchases']+=val
                    buy_due[step(d,q.coin,B)].append((zeros(),num))
            if q.refill and first_open:
                draws-=sale(draws,'restore')
            if i<4 or d>W:
                target=planned(q,d,i,known,paid0,a0)
                if q.ops_buffer and DAYS[i]-d<=q.look:
                    target=target+fixed(q.spend/365)*(DAYS[i]-d)
                gap=pos(target-cash-tagged-contracted-totals['principal_pending'])*alive
                if "financing_gate" in tape:gap=gap*tape["financing_gate"][d]
                if (not q.monthly or first_open) and np.any(gap) and (not q.avoid_late or step(d,q.equity,EQ)<=DAYS[i]):
                    if q.channel in ('dual','preferred'):gap=pos(gap-place(gap,True))
                    if q.channel in ('dual','common'):gap=pos(gap-place(gap))
                if q.wait:streak=np.where(gap>0,streak+1,0)
                if q.board=='btc' and d>=approvals[i] and np.any(gap) and (not q.one_time or i==0):
                    if q.wait:gap=np.where((streak>q.wait)|(step(d,q.coin,B)>=DAYS[i]),gap,0)
                    # A limited permission covers the nearest claim only. An open mandate
                    # separately permits prefunding other scheduled principal.
                    if q.lead!=-1:
                        nearest=rate100(FACES_LIST[i]*known[i])
                        if i==3:nearest+=FACES_LIST[0]-rate100(FACES_LIST[0]*known[0])
                        gap=np.minimum(gap,pos(nearest-cash-tagged-contracted-totals['principal_pending']))
                    if np.any(gap) and (not q.avoid_late or step(d,q.coin,B)<=DAYS[i]):sale(gap,'principal')
        # Accounting identities hold also on the stopped rows, which remain frozen.
        assert np.all(cash+res+tagged==control)
        assert min(cash.min(),res.min(),tagged.min(),contracted.min(),pending_btc.min(),draws.min(),
                   bb_room.min(),room.min(),pref_room.min(),cshares.min())>=0
        assert np.all(sold<=q.initial_btc+1e-6)
        capture(d)
    return dict(detail=detail,cum=cum,flow=flows,snap=snapshots,stop=stop,code=code,q=q,end=end)


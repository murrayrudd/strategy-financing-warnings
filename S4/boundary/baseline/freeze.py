"""Rebuild the public filing record and conditional claims at a fixed cutoff. No network."""
from pathlib import Path
from datetime import date, timedelta, datetime
from collections import defaultdict
import csv
from ledger import Ledger, D, MILLION as M, ZERO, money, check, stamp

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
OUT=ROOT/'results'
CUTOFF='2026-12-16T16:00:00'
def read(name):
    with (DATA/(name+'.csv')).open(encoding='utf8',newline='') as f:
        result=list(csv.DictReader(f))
    check(all(None not in r and None not in r.values() for r in result),name+' malformed')
    return result

def write(name,rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader();w.writerows(rows)

FILES={r['id']:r for r in read('sec')}

def known(table,cut=CUTOFF):
    """Filter on EDGAR acceptance, never on the report title or period end."""
    check(stamp(cut)<=stamp(CUTOFF),'New information requires a new vintage')
    rows=read(table)
    return [r for r in rows if all(stamp(FILES[v]['accepted_et'])<=stamp(cut)
               for k,v in r.items() if k=='source' or k.endswith('_source'))]

def policy(cut=CUTOFF):
    out={}
    for r in sorted(known('authority',cut),key=lambda x:FILES[x['source']]['accepted_et']):
        out[r['rule']]=D(r['value'])
    return out

def public(cut):
    weeks=known('initial',cut)+known('weekly',cut)
    w=weeks[-1] if weeks else {}
    rules=policy(cut)
    jan=sum(r['record_date'].startswith('2027-01') for r in known('declarations',cut))
    return dict(review_et=cut,week_ending=w.get('period_end',''),source=w.get('source',''),
         reserve_m=w.get('reserve_end_m',''),usd_cash_m=w.get('cash_end_m',''),btc=w.get('btc_end',''),
         preferred_authorized_m=rules.get('preferred_ceiling',''),
         preferred_remaining_m=w.get('preferred_room_m',''),november_release_disclosed='release_cap' in rules,
         january_per_share_rows_known=jan)

def historical_dates():
    start=date(2026,10,2)
    fridays=[str(start+timedelta(days=i*7))+'T16:00:00' for i in range(11)]
    extra=['2026-11-23T08:00:13','2026-11-23T08:00:14','2026-12-14T08:00:17',
           '2026-12-14T08:00:18','2026-12-16T08:00:14','2026-12-16T08:00:15',CUTOFF]
    return [public(x) for x in sorted(fridays+extra)]

def total(rows,field):
    return sum((D(r[field]) for r in rows),ZERO)

def historical(weeks,facts):
    # Retrospective reconciliation only. Missing items stay visible.
    r0,c0,b0=facts['sep_reserve'],facts['sep_cash'],facts['sep_btc']
    p0=facts['sep_traded_pref_room'];limit=D(2000); out=[]
    for w in weeks:
        s=w['source'];v=lambda k:D(w[k]); updated=policy(FILES[s]['accepted_et'])['preferred_ceiling']
        draw=w['reserve_draw_m']; rb=w['repurchase_from_cash_m']
        residual=v('strc_cost_m')-v('mstr_buybacks_m')-v('repurchase_interest_income_m')
        assumed= D(rb) if rb else residual
        transfer=v('release_upper_m') # comparison uses full cap as an assumption
        expected_cash=c0+v('mstr_cash_m')+transfer-assumed-v('btc_from_cash_m')
        expected_reserve=r0-D(draw)-transfer if draw else None
        room_est=p0+(updated-limit)-v('strc_cost_m')
        out.append(dict(period_end=w['period_end'],source=s,public_et=FILES[s]['accepted_et'],
           mstr_net_m=v('mstr_net_m'),mstr_unassigned_m=v('mstr_net_m')-v('mstr_btc_m')-v('mstr_buybacks_m')-v('mstr_cash_m'),
           btc_cost_unassigned_m=v('btc_spend_m')-v('mstr_btc_m')-v('btc_from_cash_m'),
           strc_cost_unassigned_m=residual-(D(rb) if rb else ZERO),
           unassigned_as_cash_sensitivity_m=ZERO if rb else residual,
           release_if_full_m=transfer,cash_expected_m=expected_cash,cash_reported_m=v('cash_end_m'),
           cash_residual_m=v('cash_end_m')-expected_cash,reserve_expected_m=expected_reserve,
           reserve_reported_m=v('reserve_end_m'),reserve_residual_m=v('reserve_end_m')-expected_reserve if draw else '',
           room_expected_m=room_est,room_reported_m=v('preferred_room_m'),room_residual_m=v('preferred_room_m')-room_est,
           btc_change_less_buys=v('btc_end')-b0-v('btc_bought'),cash_source='reported' if rb else 'hypothesis',
           note=w['source_note']))
        r0,c0,b0,p0,limit=v('reserve_end_m'),v('cash_end_m'),v('btc_end'),v('preferred_room_m'),updated
    return out

def strc_bridge(weeks,base,f):
    first=[w for w in weeks if w['period_end']<='2026-10-25']
    recent=[w for w in weeks if w['period_end']>'2026-10-25']
    trades=total(first,'strc_repurchase_shares')
    count=f['oct_strc']-trades
    diff=f['oct_cost']-total(first,'strc_cost_m')
    oct25=base-f['oct_strc']
    check(f['sep_ytd_strc']+f['oct_strc']==f['oct_ytd_strc'],'YTD tie failed')
    seq=[('2026-09-30','Q','Quarter-end issued shares',base,base),
         ('2026-10-25','1005 through 1026','Less weekly trades',-trades,base-trades),
         ('2026-10-25','Q and 1029','Less inferred timing difference',-count,oct25)]
    n=oct25
    for r in recent:
        flow=-D(r['strc_repurchase_shares']); n+=flow
        seq.append((r['period_end'],r['source'],'Less executed repurchases',flow,n))
    rows=[dict(as_of=a,source=s,description=m,change_shares=x,shares_proxy=t) for a,s,m,x,t in seq]
    return rows,n,count,diff

# New York Fed business dates for the calendar span used below. No assumed early closes.
HOLIDAYS={'2026-12-25','2027-01-01','2027-01-18','2027-02-15','2027-05-31',
 '2027-06-19','2027-07-04','2027-07-05','2027-09-06','2027-10-11','2027-11-11','2027-11-25','2027-12-25'}
def move(day,n):
    x=date.fromisoformat(day)
    for _ in range(abs(n)):
        while True:
            x+=timedelta(days=1 if n>0 else -1)
            check(date(2026,12,1)<=x<=date(2027,12,31),'Outside calendar')
            if x.weekday()<5 and str(x) not in HOLIDAYS:break
    return str(x)

def terms(preferred,notes,shares,fx):
    byseries=[];annual=ZERO
    for r in preferred:
        code=r['ticker']
        v=shares[code]*D(r['stated'])*D(r['annual_rate'])
        conv=fx if r['currency']=='EUR' else D(1)
        usd=money(v*conv);annual+=usd
        byseries.append(dict(item=code,shares_or_usd_face=shares[code],native=r['currency'],annual_rate=r['annual_rate'],
            annual_native=v,annual_usd=usd,source='Q and trade bridge' if code=='STRC' else 'Q'))
    for r in notes:
        face=D(r['principal_usd']);usd=money(face*D(r['rate']));annual+=usd
        byseries.append(dict(item=r['series'],shares_or_usd_face=face,native='USD',annual_rate=r['rate'],
            annual_native=usd,annual_usd=usd,source='Q'))
    return byseries,annual

def declarations(shares,fx):
    claims=[]
    for d in known('declarations'):
        dt=d['record_date'];day=d['payment_date'];symbol=d['ticker']
        if symbol=='STRC' or dt[:7]=='2027-01':
            check(move(dt,1)==day,dt+' payment date differs from filed schedule')
        volume=shares[symbol]
        native=D(d['per_share_native'])*volume
        usd=money(native*(fx if d['currency']=='EUR' else 1))
        claims.append(dict(payment_date=day,ticker=symbol,record_date=dt,source=d['source'],
            accepted_et=FILES[d['source']]['accepted_et'],currency=d['currency'],dps=d['per_share_native'],
            assumed_shares=volume,proxy_native=money(native),usd_proxy=usd,
            period='already in observation' if day<='2026-12-13' else
             'scheduled before or on cutoff' if day<=CUTOFF[:10] else 'declared by cutoff and payable later'))
    return sorted(claims,key=lambda x:(x['payment_date'],x['ticker'],x['record_date']))

def coupon_schedule(notes):
    rows=[]
    for n in notes:
        for year in (2026,2027):
            for md in (n['semiannual_month_day_1'],n['semiannual_month_day_2']):
                date_due=str(year)+'-'+md
                if '2026-12-13'<date_due<='2027-12-16' and D(n['rate']):
                    check(move(str(date.fromisoformat(date_due)-timedelta(days=1)),1)==date_due,
                          'Check coupon business day')
                    rows.append(dict(date=date_due,series=n['series'],source='Q',
                        amount_usd=money(D(n['rate'])*D(n['principal_usd'])/2),
                        assumption='No retirement before coupon record date'))
    return sorted(rows,key=lambda x:x['date'])

def make_context():
    w=known('weekly'); p=known('preferred'); n=known('terms')
    facts={r['name']:D(r['value']) for r in known('facts')}
    market={r['field']:D(r['value']) for r in read('market')}
    fx=market['eurusd']; shares={r['ticker']:D(r['shares_20260930']) for r in p}
    share_table,shares['STRC'],overlap,bridge=strc_bridge(w,shares['STRC'],facts)
    items,floor=terms(p,n,shares,fx)
    check(total(n,'principal_usd')==facts['sep_notes']*M,'Note face mismatch')
    check(market['strc']<policy()['strc_issue_floor'],'Reconsider current STRC access')
    return dict(weeks=w,p=p,notes=n,facts=facts,market=market,fx=fx,shares=shares,share_table=share_table,
            overlap=overlap,bridge=bridge,items=items,floor=floor,claims=declarations(shares,fx),
            coupons=coupon_schedule(n),last=w[-1])

def opening(c,withheld=ZERO,extra_floor=ZERO):
    w=c['last']
    return Ledger(cash=D(w['cash_end_m'])*M-withheld,reserve=D(w['reserve_end_m'])*M,
        floor=c['floor']+extra_floor,coins=D(w['btc_end']),preferred_room=D(w['preferred_room_m'])*M,
        common_room=policy()['common_room']*M,mstr_room=D(w['common_atm_room_m'])*M,
        last=w['period_end']+'T23:59:59')

def replay(c,withheld=ZERO,extra_floor=ZERO):
    """Illustrative schedule only. Payment dates below use a bookkeeping ordering within each day."""
    b=opening(c,withheld,extra_floor)
    after=c['last']['period_end']; grouped=defaultdict(lambda:ZERO)
    for r in c['claims']:
        if r['payment_date']>after:
            grouped[(r['payment_date'],'dividend',r['ticker'])]+=r['usd_proxy']
    for x in c['coupons']:
        if x['date']<='2027-02-01':
            grouped[(x['date'],'interest',x['series'])]+=x['amount_usd']
    rank=['interest','STRF','STRC','STRE','STRK','STRD']
    for (day,kind,code),amount in sorted(grouped.items(),key=lambda kv:(kv[0][0],
       rank.index(kv[0][2] if kv[0][1]=='dividend' else 'interest'))):
        b.pay(day+'T12:00:00',kind,amount,code)
    return b


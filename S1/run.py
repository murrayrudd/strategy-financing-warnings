"""Reproduce the step-one ledger, statement checks and bounded demonstrations."""
import calendar, json
from datetime import date, timedelta
from collections import defaultdict
from decimal import Decimal as D
from ledger import MILLION as M, ZERO, check, money
from freeze import (known,policy,public,read,write,total,move,make_context,historical_dates,historical,
                     replay,CUTOFF,FILES,ROOT)

def reallocation(c):
    w={v['source']:v for v in c['weeks']}
    a,b,d=w['1116'],w['1123'],w['1130']
    cap=D(b['release_upper_m'])
    # Directly reported uses over the two weeks, avoiding the intermediate $1.09bn rounded cash observation.
    changes=[b,d]
    from_cash=total(changes,'repurchase_from_cash_m')+total(changes,'btc_from_cash_m')
    from_reserve=total(changes,'reserve_draw_m')
    incoming=total(changes,'mstr_cash_m')
    estimate=D(d['cash_end_m'])-D(a['cash_end_m'])+from_cash-incoming
    implied=D(a['reserve_end_m'])-D(d['reserve_end_m'])-from_reserve
    # Cash opening and closing plus 3 reported uses, each to $0.1m. Reserve endpoints to $10m.
    cash_err=D('0.05')*5; res_err=D(5)*2+D('0.05')*2
    lower=max(ZERO,estimate-cash_err,implied-res_err)
    upper=min(cap,estimate+cash_err,implied+res_err)
    check(lower<=upper,'Permission and rounding sets do not overlap')
    return [dict(basis='cash',start_20261115_m=a['cash_end_m'],uses_m=from_cash,other_in_m=incoming,
            end_20261129_m=d['cash_end_m'],transfer_implied_m=estimate,rounding_tolerance_m=cash_err),
        dict(basis='reserve',start_20261115_m=a['reserve_end_m'],uses_m=from_reserve,other_in_m=0,
            end_20261129_m=d['reserve_end_m'],transfer_implied_m=implied,rounding_tolerance_m=res_err)],lower,upper

def daily(b):
    byday=defaultdict(list)
    for ev in b.logs:
        byday[ev['at_et'][:10]].append(ev)
    days=[]
    for day,events in byday.items():
        amounts=defaultdict(lambda:ZERO)
        for ev in events:
            if ev['event']=='opening':continue
            key=ev['reference'] if ev['event']=='dividend' else ev['event']
            amounts[key]+=ev['amount_usd']
        final=events[-1]
        days.append(dict(payment_date=day,status='published pools' if len(days)==0 else
            'scheduled to cutoff' if day<=CUTOFF[:10] else 'declared by cutoff and payable later',
            **{k:amounts[k] for k in ['STRF','STRC','STRE','STRK','STRD','interest']},
            total_usd=sum(amounts.values(),ZERO),reserve_proxy_usd=final['end_reserve_usd'],
            cash_proxy_usd=final['end_cash_usd'],excess_over_floor_usd=final['eligible_reserve_usd']))
    return days

def first_put_clock(c):
    day=c['notes'][0]['first_put']
    return [dict(event='Company notice latest date and holder notice window opens',date_et=move(day,-20),
        clock_et='opening for holders',basis='20 NY Fed business days before put',source='I section 15.01'),
        dict(event='Last tender and withdrawal deadline',date_et=move(day,-2),clock_et='17:00',
         basis='2 NY Fed business days before put',source='I sections 1.01 and 15.01 to 15.03'),
        dict(event='Paying agent must have funds',date_et=day,clock_et='11:00',basis='By cutoff on put day',
         source='I section 15.04')]

def scenario(c,earmark=ZERO,availability=ZERO,put=D(1),release='none',trace=False):
    """One controlled funding test. Future payments after the declared period are assumptions."""
    check(earmark>=0 and availability>=0 and ZERO<=put<=1,'Invalid sensitivity')
    b=replay(c,withheld=earmark+availability)
    maturity=c['notes'][0]['first_put']
    principal=money(put*D(c['notes'][0]['principal_usd']))
    # Only stated dividend rates and shares for this exercise. No future declarations are attributed to the company.
    native={r['item']:D(r['annual_usd']) for r in c['items'] if r['item'].startswith('STR')}
    flows=defaultdict(lambda:ZERO)
    dt=date(2027,2,1)
    while dt.isoformat()<maturity:
        pay=move(str(dt),1)
        for sec in ['STRF','STRC','STRK','STRD']:
            flows[(pay,sec)]+=native[sec]/12/calendar.monthrange(dt.year,dt.month)[1]
        dt+=timedelta(days=1)
    for dt in ['2027-03-31','2027-06-30']:
        flows[(dt,'STRE')]+=native['STRE']/4
    for r in c['coupons']:
        if '2027-02-01'<r['date']<=maturity:flows[(r['date'],'interest')]+=r['amount_usd']
    order=['interest','STRF','STRC','STRE','STRK','STRD']
    for (day,kind),amount in sorted(flows.items(),key=lambda q:(q[0][0],order.index(q[0][1]))):
        # Use 09:00 for the illustration. The only contractual time used in this test is 11:00 for principal.
        b.pay(day+'T09:00:00','interest' if kind=='interest' else 'dividend',money(amount),kind)
    check(not b.shortfalls,'Intervening cash failure. Report separately before doing a principal-only comparison.')
    gross_gap=max(ZERO,principal-b.cash);room=max(ZERO,b.reserve-b.floor)
    if release!='none':
        check(release in {'before','after'},'Unknown release variant')
        if release=='before' and gross_gap:
            b.board(maturity+'T10:00:00','release',gross_gap)
            if room>0:b.transfer(maturity+'T10:30:00',min(room,gross_gap))
        # In the late case the policy ends at the missed deposit deadline. No post-stop operation.
    available=b.cash
    pre=b.reserve
    uncovered=b.pay(maturity+'T11:00:00','principal',principal,'2028 put')
    if trace:return b
    return dict(usd_cash_earmarked=earmark,cash_unavailable=availability,exercise=put,
        authority_at_deadline=release,put_principal_usd=principal,
        eligible_cash_before_transfer_usd=money(D(c['last']['cash_end_m'])*M-earmark-availability),
        reserve_excess_before_transfer_usd=room,unrestricted_gap_before_transfer_usd=gross_gap,
        transfer_by_deadline_usd=gross_gap-uncovered,usable_cash_at_deadline_usd=available,
        reserve_at_deadline_usd=pre,uncovered_principal_usd=uncovered,
        btc_sold=b.coins_sold,payment_stop=b.halted)

def first_cross_quarter(c):
    start=known('initial')[0]
    end=c['weeks'][0]
    f=c['facts']
    uses=f['first_fullweek_cash_strc']+f['first_fullweek_cash_btc']
    return [dict(week_start='2026-09-28',week_end='2026-10-04',pool=key,opening_m=start[col],
          draw_m=x,reported_m=end[col],residual_m=D(end[col])-D(start[col])+x)
          for key,col,x in [('USD Cash','cash_end_m',uses),('USD Reserve','reserve_end_m',f['first_fullweek_draw'])]]

def december_check(c):
    """One retrospective amount check using adjacent trade-count endpoints and declared DPS."""
    bydate={v['as_of']:v['shares_proxy'] for v in c['share_table']}
    # Dividend on Dec 4 is payable Dec 7. Start with the last count before that record-date week.
    rates=[r for r in c['claims'] if '2026-12-07'<=r['payment_date']<='2026-12-13']
    check(all(r['ticker']=='STRC' for r in rates),'More than one dividend class')
    per=total(rates,'dps')
    low=money(per*bydate['2026-12-13'])
    high=money(per*bydate['2026-11-29'])
    paid=D(c['last']['reserve_draw_m'])*M
    return [dict(start='2026-12-07',end='2026-12-13',record_first=rates[0]['record_date'],
        record_last=rates[-1]['record_date'],aggregate_per_share=per,
        earlier_count=bydate['2026-11-29'],later_count=bydate['2026-12-13'],
        lower_if_monotonic_usd=low,upper_if_monotonic_usd=high,disclosed_draw_usd=paid,
        inside_range=low<=paid<=high)]

def build():
    c=make_context();w=c['weeks'];f=c['facts'];obs=c['last']
    b=replay(c);d=daily(b);hist=historical(w,f)
    compare,lower,upper=reallocation(c)
    for name,rows in [('december_check',december_check(c)),('quarter_boundary',first_cross_quarter(c)),('review_asof',historical_dates()),('weekly_checks',hist),
        ('strc_bridge',c['share_table']),('annual_claims',c['items']),('scheduled_claims',c['claims']),
        ('coupon_dates',c['coupons']),('payment_days',d),('ledger',b.logs),('november_transfer',compare),
        ('put_clock',first_put_clock(c))]:
        write(name,rows)
    # Earmarks are alternative uses of the same dollars. Never add the two secured-debt sensitivities.
    pressure=[scenario(c,amount,res,frac,appr) for amount in
              [ZERO,f['facility_ceiling']*M,f['sep_other_debt']*M] for res in
              [ZERO,D(obs['mstr_cash_m'])*M] for frac in [ZERO,D('0.5'),D('1')]
              for appr in ['none','before','after']]
    write('funding_cases',pressure)
    template=(ROOT/'review_template.html').read_text(encoding='utf8')
    (ROOT/'Review.html').write_text(template.replace('__CASES__',json.dumps(pressure,default=str)),encoding='utf8')
    write('example_put_ledger',scenario(c,release='before',trace=True).logs)
    metrics=[]
    def info(k,v,unit,note):
        metrics.append(dict(measure=k,value=v,unit=unit,interpretation=note))
    info('cutoff',CUTOFF,'ET','Document acceptance gate')
    info('last_treasury_date',obs['period_end'],'date','Read together with acceptance time')
    info('mstr_shares',total(w,'mstr_shares'),'shares','ATM sales only since October 1')
    for col in ['mstr_net_m','mstr_btc_m','mstr_buybacks_m','mstr_cash_m','strc_cost_m','btc_spend_m']:
        info(col,total(w,col),'USD millions','Rounded weekly amounts aggregated from October 1 to December 13')
    info('mstr_unassigned_m',total(hist,'mstr_unassigned_m'),'USD millions','Kept as rounding or unexplained difference')
    info('strc_trade_basis',c['shares']['STRC'],'shares','Estimated shares after reported trades')
    info('bridge_share_difference',c['overlap'],'shares','Difference between October subsequent-event count and weekly trades')
    info('bridge_dollar_difference',c['bridge'],'USD millions','Equals September payable to reported precision')
    info('transfer_low',lower,'USD millions','Conditional joint rounding interval. No other pool flows.')
    info('transfer_high',upper,'USD millions','Upper end includes authority cap.')
    info('reported_reserve',D(obs['reserve_end_m'])*M,'USD','December 13 designation')
    info('reported_cash',D(obs['cash_end_m'])*M,'USD','December 13 designation')
    info('btc',obs['btc_end'],'BTC','Reported approximate holdings')
    info('one_percent',D(obs['btc_end'])/100,'BTC','Pilot scale for potential new sales')
    info('annual_floor_proxy',c['floor'],'USD','Five preferred series plus six convertibles. Other interest separate.')
    info('preferred_annual',sum(i['annual_usd'] for i in c['items'] if i['item'].startswith('STR')),'USD','Current rates and FX held fixed')
    info('cutoff_bridge',sum(x['total_usd'] for x in d if x['payment_date']<=CUTOFF[:10]),'USD','Scheduled after Dec 13 through Dec 16. Payment status unconfirmed.')
    for day in ['2026-12-16','2026-12-31','2027-01-04','2027-01-19','2027-02-01']:
        entry=next(r for r in d if r['payment_date']==day)
        info('payment_'+day,entry['total_usd'],'USD','Declared and scheduled at proxy shares')
        info('reserve_'+day,entry['reserve_proxy_usd'],'USD','No new flows outside included payments')
    info('declared_after_cutoff_usd',sum(x['total_usd'] for x in d if x['payment_date']>CUTOFF[:10]),'USD','Through 2027-02-01 inclusive')
    info('principal_only_gap',scenario(c)['uncovered_principal_usd'],'USD','Full exercise and no new cash or authority')
    info('gap_if_facility',scenario(c,earmark=f['facility_ceiling']*M)['uncovered_principal_usd'],'USD','Separate facility sensitivity only')
    info('principal_coverage_pct',round(D(obs['cash_end_m'])*M*100/D(c['notes'][0]['principal_usd']),4),'percent','December USD Cash only divided by first put face value')
    write('summary',metrics)
    return c

if __name__=='__main__':
    c=build()
    print('Step 1 rebuilt at',CUTOFF,'New York time. No external data, training or validation paths used.')


"""Retrospective observations in the previously empty prospective record. Never a model input."""
import sys
from pathlib import Path
import csv
here=Path(__file__).resolve().parent
src=here.parent/'prospective'
dst=Path(sys.argv[1]) if len(sys.argv)>1 else here/'record'
dst.mkdir(exist_ok=True)
def read(file):
    with open(src/file,newline='',encoding='utf-8-sig') as f:
        r=csv.DictReader(f)
        return r.fieldnames,list(r)
def save(name,fields,vals):
    with open(dst/name,'w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fields,lineterminator='\n')
        writer.writeheader();writer.writerows(vals)
fs,s=read('sources.csv')
fa,a=read('assessments.csv')
fn,n=read('financing_needs.csv')
ft,t=read('transactions.csv')
fo,o=read('outcomes.csv')
# Amounts in millions until converted to USD below. Transcribed 8-K Item 7.01, table and footnotes.
facts=[('1221','504333','08:00:15','2026-12-20','2026-12-18',10933462,629.5,3530104,328.3,1500,68.3,232.9,14.3,9.0,3660,1080),
       ('1228','509243','08:00:17','2026-12-27','2026-12-24',4870765,300.,2477886,242.6,0,0.,57.4,13.6,0.,3640,1140)]
for j,(idref,number,time,period_end,unset,issue,net,ret,paid,buy,cost,added,div,intpaid,res,cash) in enumerate(facts):
    pref='https://www.sec.gov/Archives/edgar/data/1050446/000119312526'+number+'/'
    source=pref+'mstr-2026'+idref+'.htm'
    s.append(dict(disclosure_id=idref,available_et='2026-12-'+idref[2:]+'T'+time,period_end=period_end,description='Strategy Form 8-K, Item 7.01. SEC acceptance time.',url=source,archive_copy=pref+'0001193125-26-'+number+'-index.htm'))
    assert abs(paid+cost+added-net)<.00001
    for k,(event,series,gross,net_amt,btc,shares,nt) in enumerate([
        ('Placement','MSTR','',net,'',issue,'Includes unsettled sales as of '+unset+'. No receipt date inferred.'),
        ('Repurchase','STRC',paid,'','',ret,'Funded by MSTR sales.'),
        ('Purchase' if buy else 'No purchase or sale','BTC',cost,'',buy,'','Funded by MSTR sales.' if buy else 'Explicit zero in Item 7.01.'),
        ('Allocation','USD Cash','',added,'','','Part of placement proceeds. Do not add twice.'),
        ('Reserve use','Preferred distributions',div,'','','','Use of the reserve.'),
        ('Reserve use','Note interest',intpaid,'','','','Reported use of the reserve.')]):
        if k==5 and not intpaid:continue
        t.append(dict(transaction_id=idref+'-'+str(k+1),assessment_first_known='W0'+str(j+3),event_type=event,series=series,gross_usd='' if gross=='' else round(gross*1.e6),net_usd='' if net_amt=='' else round(net_amt*1.e6),btc=btc,shares=shares,disclosure_ids=idref,status='Reconstructed 2027-01-01',notes='Week ending '+period_end+'. '+nt))
for i,(period,ref,btc,res,cash) in enumerate([('2026-12-13','1214 | D15',853500,3680,847.4),('2026-12-20','1221',855000,3660,1080),('2026-12-27','1228',855000,3640,1140)],1):
    x=a[i]
    x.update(status='Retrospective reconstruction on 2027-01-01',balance_period_end=period,disclosure_ids=ref,reported_btc=btc,reported_cash_usd=int(cash*1e6),reported_reserve_usd=int(res*1e6),settled_cash_for_principal_usd='unknown',unsettled_proceeds_usd='unknown',prior_cash_commitments_usd='unknown',general_cash_for_principal_basis='Scenario only. Assume reported balance settled and free.',btc_sale_authority_basis='Opening assumption retained for illustration',review_payment='not scored',review_sales='not scored',notes='Balances as of last weekly report. No imputation between reports. This is not a contemporaneous alert.')
    for r in n[:3]:
        usd=int(cash*1e6)
        gap=max(0,int(float(r['principal_usd']))-usd)
        q1=int(x['sessions_through_first_put']);q2=int(x['sessions_before_first_put'])
        n.append(dict(r,assessment_id=x['assessment_id'],estimated_cash_after_service_usd=usd,gap_usd=gap,sessions_if_same_day_receipt_usable=q1,required_usd_per_session=round(gap/q1,2),sessions_if_prior_day_receipt_required=q2,required_usd_per_session_prior_day=round(gap/q2,2),disclosure_ids='Q | I | '+ref))
for file,fields,rows in [('assessments.csv',fa,a),('financing_needs.csv',fn,n),('transactions.csv',ft,t),('outcomes.csv',fo,o),('sources.csv',fs,s)]:save(file,fields,rows)
assert len(n)==12 and len(o)==0 and len(t)==11
n0=402714357+19640250
w=here.parent/'S4/boundary/baseline/data/weekly.csv'
with w.open(encoding='utf-8-sig') as f:n0+=sum(int(v['mstr_shares']) for v in csv.DictReader(f) if v['period_end']>'2026-10-25')
assert n0==439771111
v=[]
for i,x in enumerate([a[0],a[2],a[3]]):
    count=n0+sum(row[5] for row in facts[:i])
    sat=1e8*int(x['reported_btc'])/count
    v.append(dict(period=x['balance_period_end'],btc=x['reported_btc'],share_proxy=count,sats=sat,change_pct=100*(sat/(1e8*853500/n0)-1),cash_over_face_usd=int(float(x['reported_cash_usd']))-1010000000))
save('bridge.csv',list(v[0]),v)

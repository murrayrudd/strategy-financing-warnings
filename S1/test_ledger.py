"""Boundary and accounting checks. Run with python -m unittest -v."""
import unittest
from datetime import date,timedelta
from decimal import Decimal as D
from freeze import (CUTOFF,FILES,known,policy,public,read,make_context,total,move,historical,replay)
from ledger import Ledger, MILLION as M
from run import december_check,daily,scenario,reallocation,first_cross_quarter,first_put_clock

T0='2026-12-16T09:00:00'
T1='2026-12-16T10:00:00'
T2='2026-12-16T11:00:00'
T3='2026-12-16T11:00:01'
class FilingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=make_context()
    def test_all_filings_vintage(self):
        self.assertEqual(len(FILES),19)
        self.assertTrue(all(v['accepted_et']<=CUTOFF for v in FILES.values()))
        self.assertTrue(all(r['observation_et']<=CUTOFF for r in read('market')))
        self.assertRaises(ValueError,known,'weekly','2026-12-16T16:00:01')
    def test_before_and_after_november_release(self):
        a=public('2026-11-23T08:00:13');b=public('2026-11-23T08:00:14')
        self.assertEqual((a['usd_cash_m'],a['preferred_authorized_m'],a['november_release_disclosed']),('151.2',3000,False))
        self.assertEqual((b['usd_cash_m'],b['preferred_authorized_m'],b['november_release_disclosed']),('1090',4000,True))
    def test_december_no_lookahead(self):
        self.assertEqual(public('2026-12-14T08:00:17')['btc'],'853000')
        self.assertEqual(public('2026-12-14T08:00:18')['btc'],'853500')
        self.assertEqual(public('2026-12-16T08:00:14')['january_per_share_rows_known'],0)
        self.assertEqual(public('2026-12-16T08:00:15')['january_per_share_rows_known'],124)
    def test_contiguous_flow_windows(self):
        w=self.c['weeks']
        self.assertEqual(len(w),11)
        self.assertEqual(len({r['source']for r in w}),11)
        self.assertEqual(w[0]['period_start'],'2026-10-01')
        for left,right in zip(w,w[1:]):
            self.assertEqual(str(date.fromisoformat(left['period_end'])+timedelta(days=1)),right['period_start'])
        for r in w:self.assertLess(r['period_end'],FILES[r['source']]['accepted_et'][:10])
        self.assertEqual(w[-1]['period_end'],'2026-12-13')
    def test_quarter_boundary_and_weekly_rounding(self):
        self.assertEqual([r['residual_m'] for r in first_cross_quarter(self.c)],[D('0.5'),D('2.5')])
        h=historical(self.c['weeks'],self.c['facts'])
        self.assertIsNone(h[0]['reserve_expected_m'])
        self.assertEqual(total(h,'mstr_unassigned_m'),D('0.1'))
        self.assertEqual(total(h,'btc_cost_unassigned_m'),0)
        self.assertEqual(total(h,'strc_cost_unassigned_m'),D('192.4'))
        self.assertTrue(all(abs(i['btc_change_less_buys'])<=1 for i in h))
        self.assertEqual(total(h,'btc_change_less_buys'),-1)
        for r in h:
            self.assertLessEqual(abs(r['cash_residual_m']),D('5.1') if r['source'] in ('1005','1123','1130') else D('0.2'))
            if r['reserve_residual_m']!='':self.assertLessEqual(abs(r['reserve_residual_m']),D('10.05'))
    def test_weekly_attribution(self):
        w=self.c['weeks']
        self.assertEqual(total(w,'mstr_net_m'),D('1635.3'))
        self.assertEqual(total(w,'strc_cost_m'),D('2327.5'))
        self.assertEqual(total(w,'btc_spend_m'),D('402.1'))
        self.assertEqual(total(w,'mstr_shares'),17775453)
        self.assertEqual(total(w,'mstr_cash_m'),D('153.9'))
    def test_share_timing(self):
        self.assertEqual(self.c['overlap'],370317)
        self.assertEqual(self.c['bridge'],self.c['facts']['sep_unsettled'])
        self.assertEqual(self.c['shares']['STRC'],66777231)
        self.assertEqual(round(self.c['shares']['STRC']*100/M,1),D('6677.7'))
    def test_transfer_rounding(self):
        x,low,high=reallocation(self.c)
        self.assertEqual(x[0]['transfer_implied_m'],1000)
        self.assertEqual((low,high),(D('999.75'),D('1000')))
    def test_unique_declarations_and_totals(self):
        k=read('declarations')
        self.assertEqual(len(k),159)
        self.assertEqual(len(set((r['ticker'],r['record_date'])for r in k)),159)
        self.assertEqual(total([r for r in k if r['ticker']=='STRC' and r['record_date']<'2027'],'per_share_native'),D(1))
        for sec,amount in [('STRF','0.833333333'),('STRC','1'),('STRK','0.666666667'),('STRD','0.833333333')]:
            out=[r for r in k if r['ticker']==sec and r['record_date'].startswith('2027-01')]
            self.assertEqual(len(out),31)
            self.assertLessEqual(abs(total(out,'per_share_native')-D(amount)),D('0.000000001'))
    def test_all_declared_payments_and_aggregation(self):
        b=replay(self.c)
        self.assertEqual(b.reserve,D('3411808006.89'))
        self.assertEqual(b.cash,D('847400000'))
        d={r['payment_date']:r for r in daily(b)}
        self.assertEqual(d['2026-12-31']['STRE'],D('20739000'))
        self.assertEqual(d['2026-12-31']['total_usd'],D('117943579.93'))
        self.assertEqual(d['2027-01-04']['STRC'],D('9348812.34'))
        self.assertEqual(d['2027-01-19']['total_usd'],D('12714919.10'))
        self.assertEqual(d['2026-12-15']['interest'],9000000)
    def test_weekly_draw_reconciliation(self):
        q=december_check(self.c)[0]
        self.assertEqual((q['record_first'],q['record_last']),('2026-12-04','2026-12-10'))
        self.assertEqual(q['aggregate_per_share'],D('0.23'))
        self.assertEqual(q['disclosed_draw_usd'],15700000)
        self.assertTrue(q['inside_range'])
    def test_coupon_proxy(self):
        self.assertEqual(sum(r['annual_usd'] for r in self.c['items'] if not r['item'].startswith('STR')),D('34594516.25'))
        self.assertEqual(self.c['floor'],D('1299682340.25'))
        self.assertEqual(sum(D(r['principal_usd']) for r in self.c['notes'] if r['first_put'][:4]=='2028'),4903659000)
    def test_first_put_clock(self):
        self.assertEqual([r['date_et'] for r in first_put_clock(self.c)],['2027-08-17','2027-09-13','2027-09-15'])
        self.assertEqual(move('2026-12-31',1),'2027-01-04')
        self.assertEqual(move('2027-01-15',1),'2027-01-19')
    def test_authority_and_timing(self):
        a=scenario(self.c); b=scenario(self.c,release='before');d=scenario(self.c,release='after')
        self.assertEqual(a['uncovered_principal_usd'],162600000)
        self.assertEqual(b['uncovered_principal_usd'],0)
        self.assertEqual(b['transfer_by_deadline_usd'],162600000)
        self.assertEqual(a['uncovered_principal_usd'],d['uncovered_principal_usd'])
        self.assertEqual(a['btc_sold']+b['btc_sold']+d['btc_sold'],0)
    def test_alternative_encumbrances(self):
        self.assertEqual(scenario(self.c,earmark=D('31.1')*M)['uncovered_principal_usd'],193700000)
        self.assertEqual(scenario(self.c,put=D('0.5'))['uncovered_principal_usd'],0)
        self.assertRaises(ValueError,scenario,self.c,put=D('1.1'))

class LedgerTests(unittest.TestCase):
    def test_above_floor_first(self):
        b=Ledger(15,100,90)
        self.assertEqual(b.pay(T0,'interest',13,'coupon'),0)
        self.assertEqual((b.cash,b.reserve,b.replenishable),(12,90,10))
    def test_principal_and_stop(self):
        b=Ledger(10,200,0)
        self.assertEqual(b.pay(T0,'principal',12,'first put'),2)
        self.assertEqual(b.reserve,200)
        self.assertRaises(ValueError,b.board,T1,'release',3)
    def test_no_permission_reuse(self):
        b=Ledger(5,100,50)
        self.assertRaises(ValueError,b.transfer,T0,10)
        b.board(T0,'release',15);b.transfer(T1,15)
        self.assertEqual(b.wealth(),105)
        self.assertRaises(ValueError,b.transfer,T2,1)
    def test_authority_separate_from_floor(self):
        b=Ledger(0,100,70)
        b.board(T0,'release',50)
        self.assertRaises(ValueError,b.transfer,T1,40)
        b.board(T1,'reset_floor',60);b.transfer(T2,40)
        self.assertEqual(b.cash,40)
    def test_headroom_without_placement(self):
        b=Ledger(0,10,5,mstr_room=1000)
        self.assertRaises(ValueError,b.issue_common,T0,'a',4,10,1,T1)
    def test_trade_settlement_and_delayed_receipt(self):
        b=Ledger(1,0,0,mstr_room=1000,placement_room=100)
        b.issue_common(T0,'new',4,12,2,T2)
        self.assertEqual(b.wealth(),1)
        self.assertRaises(ValueError,b.settle,T1,'new')
        b.settle(T2,'new')
        self.assertEqual(b.pay(T2,'principal',47,'put'),0)
        self.assertRaises(ValueError,b.settle,T2,'new')
        self.assertEqual((b.common_issued,b.placement_room,b.mstr_room),(4,52,952))
    def test_late_issue_cannot_cure(self):
        b=Ledger(1,0,0,mstr_room=50,placement_room=50)
        b.issue_common(T0,'late',4,12,2,T3)
        self.assertEqual(b.pay(T2,'principal',47,'put'),46)
        self.assertRaises(ValueError,b.settle,T3,'late')
    def test_direct_btc_proceeds(self):
        b=Ledger(0,30,20,coins=10)
        b.sell(T0,'trade',2,5,1,T1,'dividend',9)
        b.settle(T1,'trade')
        self.assertEqual(b.pay(T2,'principal',7,'put'),7)
        self.assertEqual(b.tagged['dividend'],9)
        self.assertEqual(b.coins_sold,2)
    def test_sale_for_principal_needs_permission(self):
        b=Ledger(0,10,10,coins=5)
        self.assertRaises(ValueError,b.sell,T0,'trade',1,20,0,T1,'principal',20)
        b.board(T0,'sale_for_principal',20);b.sell(T0,'trade',1,20,0,T1,'principal',20)
        b.settle(T1,'trade');b.pay(T2,'principal',20,'put')
        self.assertFalse(b.halted)
    def test_build_cap_is_gross(self):
        b=Ledger(0,0,0,coins=10,build_room=20)
        b.sell(T0,'build',1,20,2,T1,'build')
        self.assertRaises(ValueError,b.sell,T0,'another',1,1,0,T1,'build')
        b.settle(T1,'build')
        self.assertEqual((b.cash,b.reserve),(0,18))
    def test_restoration_not_repeated(self):
        b=Ledger(0,100,40,coins=10,build_room=5)
        self.assertRaises(ValueError,b.sell,T0,'r',1,10,0,T1,'restore')
        b.pay(T0,'dividend',10,'preferred')
        b.sell(T0,'r',1,10,0,T1,'restore')
        self.assertRaises(ValueError,b.sell,T0,'r2',1,10,0,T1,'restore')
        b.settle(T1,'r');self.assertEqual((b.reserve,b.build_room),(100,5))
    def test_program_separation_and_no_twice(self):
        b=Ledger(0,100,0,coins=10,preferred_room=20,common_room=8)
        b.sell(T0,'rep',1,20,0,T1,'preferred_repurchase',20)
        self.assertRaises(ValueError,b.sell,T0,'again',1,20,0,T1,'preferred_repurchase',20)
        b.settle(T1,'rep')
        self.assertEqual(b.pay(T2,'common_repurchase',8,'common'),8)
        b.pay(T3,'preferred_repurchase',20,'STRC')
        self.assertEqual((b.preferred_room,b.common_room,b.reserve),(0,8,100))
    def test_no_backdating(self):
        b=Ledger(10,0,0,last=T1)
        self.assertRaises(ValueError,b.pay,T0,'operations',5,'opex')
        self.assertRaises(ValueError,b.pay,T1,'operations',-2,'opex')
    def test_no_phantom_coins(self):
        b=Ledger(20,10,0,coins=2)
        b.pay(T0,'purchase_btc',20,'btc',btc_received=D('0.5'))
        self.assertEqual(b.coins,D('2.5'))
        self.assertEqual(b.pay(T1,'purchase_btc',20,'btc',btc_received=1),20)
        self.assertEqual(b.coins,D('2.5'))
    def test_preferred_is_distinct(self):
        b=Ledger(0,10,10)
        self.assertEqual(b.pay(T0,'dividend',4,'A'),4)
        self.assertFalse(b.halted)
        self.assertEqual(b.pay(T1,'operations',1,'opex'),1)
        self.assertTrue(b.halted)
if __name__=='__main__':unittest.main()


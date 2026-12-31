"""Clock, feature provenance, alerting, measurement and freeze tests. No independent case generation."""
from primary import *
from independent_design import register
import unittest
class TestPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=market(12)
        cls.v=run(cls.p,branches()[5])
        cls.x=public_features(cls.p,cls.v)
        cls.y=outcomes(cls.v)
    def test_clock(self):
        self.assertEqual(len(DATES),92)
        self.assertEqual(mark_time(DATES[-1]),'2028-09-08')
        self.assertEqual(mark_time(DATES[-1]+90),'2028-12-07')
        self.assertTrue(np.all(np.diff(DATES[1:])==7))
        self.assertEqual(DATES[1],2)
    def test_budget_opening(self):
        a=control_budget()
        self.assertAlmostEqual(a['gap365'][0],162.6,6)
        self.assertEqual(a['service_gap'][0],0)
        self.assertEqual(a['gap180'][0],0)
        self.assertAlmostEqual(a['usable_excess'][0],2359.96553,4)
        self.assertAlmostEqual(DIV[ix('2027-02-01')]+N0*UNIT[ix('2027-02-01')],247.83986384,6)
    def test_due_with_cash(self):
        z=lambda x:np.array([x],float)
        d=PUT-5
        a=cash_budget(d,d,z(847.4),z(3000),z(N0),z(0),z(200),z(9999))
        self.assertAlmostEqual(a['hard_gap'][0],162.6)
        self.assertEqual(a['pooled_gap'][0],0)
        self.assertEqual(a['first_due'][0],5)
        self.assertEqual(a['pace_gap'][0],0)
        self.assertAlmostEqual(a['slow_gap'][0],162.6)
        self.assertAlmostEqual(a['need_per_session'][0],81.3)
    def test_on_deadline(self):
        z=lambda x:np.array([x],float)
        a=cash_budget(PUT-1,PUT-1,z(847.4),z(2700),z(N0),z(0),z(1000),z(9999))
        self.assertAlmostEqual(a['too_late'][0],162.6)
        self.assertAlmostEqual(a['pace_gap'][0],162.6)
    def test_new_information(self):
        stop_at=ix('2027-09-03')
        alt={k:v.copy() for k,v in self.p.items()}
        for k in ['p','b','s','k','kp']:alt[k][stop_at+1:]*=.9
        alt['tenders'][0]=0
        alt['tenders'][1:]=1
        w=run(alt,branches()[5]);f=public_features(alt,w)
        for k in PUBLIC:
            self.assertTrue(np.array_equal(f[k][:,DATES<=stop_at],self.x[k][:,DATES<=stop_at]),k)
    def test_only_public_predictors(self):
        for k in ['price','calendar','basic','uses','access']:
            self.assertLessEqual(set(SETS[k]),PUBLIC)
        self.assertFalse(set(DISC+PRIVATE)&PUBLIC)
        self.assertFalse(PUBLIC&{'parent','branch','actual','stops','sales_next','code','lag','linked'})
    def test_lag_only_changes_observer(self):
        prev=self.v['flow']['sale'].copy()
        x7=public_features(self.p,self.v,7)
        y7=outcomes(self.v,7)
        self.assertTrue(np.array_equal(self.v['flow']['sale'],prev))
        self.assertTrue(np.array_equal(y7['pay'],self.y['pay']))
        self.assertTrue(np.array_equal(y7['observed'],self.y['observed']))
        self.assertTrue((x7['stale']>=self.x['stale']).all())
        self.assertTrue(np.array_equal(x7['price'],self.x['price']))
    def test_prior_known(self):
        for extra in [0,7,14]:
            for d,(t,j) in vintage(extra).items():
                self.assertLess(t,j);self.assertLessEqual(j,d)
        self.assertEqual(vintage()[ix('2027-09-03')][0],ix('2027-08-29'))
    def test_bank_holiday_quote(self):
        self.assertEqual(prev_open(ix('2026-12-25')),ix('2026-12-24'))
        self.assertEqual(step(ix('2027-09-03'),1),ix('2027-09-07'))
    def test_public_gap_monotonicity(self):
        for a,b in [('hard_gap','service_gap'),('pooled_gap','service_gap'),('pace_gap','slow_gap'),
                    ('slow_gap','service_gap'),('gap0','gap50'),('gap50','service_gap')]:
            self.assertTrue((self.x[a][self.y['live']]<=self.x[b][self.y['live']]+.001).all())
    def test_no_retagging(self):
        a=run(self.p,branches()[7])
        x=public_features(self.p,a)
        # The balance shown as current cash excludes principal-only receipts.
        for j,d in enumerate(DATES):
            t=vintage()[d][0]
            if t>0:
                self.assertTrue(np.allclose(x['reported_cash'][:,j],a['cum']['cash'][t]/M))
                self.assertTrue(np.allclose(x['tag'][:,j],a['cum']['principal_only'][t]/M))
    def test_reconstruction(self):
        a=run(self.p,branches()[9]);y=outcomes(a)
        z=np.cumsum(a['flow']['sale'],axis=0)
        for j,d in enumerate(DATES):
            t=max(0,vintage()[d][0])
            for i in range(12):
                when=np.flatnonzero(z[d+1:d+91,i]-z[d,i]>=.01*(H-z[t,i]))
                if y['live'][i,j]:self.assertEqual(y['lead'][i,j],when[0]+1 if len(when) else 0)
    def test_after_stop(self):
        v=run(self.p,Rule('fixture',access='closed'))
        o=outcomes(v)
        self.assertTrue((o['stop']==PUT).all())
        self.assertFalse(o['live'][:,DATES>=PUT].any())
        self.assertTrue(o['pay'][:,(DATES<PUT)&(DATES+90>=PUT)].all())
        self.assertFalse(o['sale'].any())
    def test_same_report_opposite_stop(self):
        tape=market(5);tape['k'][:]=0;tape['tenders'][:]=1
        a,b=[run(tape,q) for q in branches()[5:7]]
        x,z=[public_features(tape,v) for v in (a,b)]
        self.assertTrue(np.array_equal(a['flow']['sale'][:PUT],b['flow']['sale'][:PUT]))
        self.assertTrue((a['stop']!=PUT).all() and (b['stop']==PUT).all())
        for k in PUBLIC:self.assertTrue(np.array_equal(x[k][:,DATES<PUT],z[k][:,DATES<PUT]),k)
    def test_daily_and_weekly_quantity(self):
        v=run(self.p,branches()[0]);v['stop'][:]=0
        s=v['flow']['sale'];s[:]=0
        s[2]=100;s[3]=8534;s[92]=1;s[93]=2000
        y=outcomes(v)
        self.assertEqual(y['observed'][0,1],8535)
        self.assertEqual(y['lead'][0,1],90)
        self.assertEqual(y['evt'][0,0],3)
    def test_episode_washout(self):
        v=run(self.p,branches()[0]);v['stop'][:]=0
        z=v['flow']['sale'];z[:]=0
        for d in [12,140,325]:z[d]=9000
        y=outcomes(v)
        self.assertEqual(y['evt'][0,:3].tolist(),[12,325,-1])
        self.assertTrue(np.all(y['first'][0,:2]==[12,325]))
    def test_crossing_before_stop(self):
        v=run(self.p,branches()[0]);v['stop'][:]=50
        v['flow']['sale'][:]=0;v['flow']['sale'][30]=8600
        y=outcomes(v)
        self.assertTrue((y['sale'][:,0]&y['pay'][:,0]).all())
        self.assertFalse(normalize(y,'sale')['comp'][:,0].any())
    def test_open_alert_holds(self):
        a=np.ones((2,len(DATES)),bool)
        dates,renew=activate(a)
        self.assertTrue((np.diff(DATES[dates],axis=1)>90).all())
        self.assertTrue(renew[:,1:].all())
        self.assertEqual(DATES[dates[0]].tolist(),[0,93,184])
    def test_last_alert_count(self):
        raw=np.zeros((1,len(DATES)),bool);raw[:,-1]=True
        t,r=activate(raw)
        self.assertEqual(t.tolist(),[[91,92,92]])
        self.assertFalse(r.any())
    def test_late_cost(self):
        shape=(1,len(DATES));z=np.zeros(shape,dtype='int16');z[0,0]=6
        o=dict(events=np.ones(1),el=z,early=np.ones(1),first=z,unsold=z*0,comp=z<0,valid=z>=0,truth=z>0)
        a,*_=decisions(z>0,o)
        self.assertAlmostEqual(a['loss'][0],5.1)
        self.assertEqual(a['late'][0],1)
        z[0,0]=7
        b,*_=decisions(z>0,o)
        self.assertAlmostEqual(b['loss'][0],.1)
    def test_seeds(self):
        q=register();self.assertEqual(len(q),18)
        nums=[v[k] for v in q for k in ('seed','auxiliary_seed','bootstrap_seed')]
        self.assertTrue(len(set(nums))==54 and SEED not in nums)
        self.assertEqual(sum(v['n'] for v in q),10500)
    def test_groups(self):
        self.assertEqual([(parents()==k).sum() for k in ('fit','tune','audit')],[1200,400,400])
        a=parents()
        top=[set(np.where(a==k)[0]) for k in ('fit','tune','audit')]
        self.assertFalse(top[0]&top[1] or top[0]&top[2] or top[1]&top[2])
class Frozen(unittest.TestCase):
    def test_models(self):
        fit=readfile(ROOT/'results','models')
        for e in ['sale','pay']:
            for r in fit[e]['prim']:
                self.assertLessEqual(len(r['rule']),4);self.assertLessEqual(set(r['rule']),PUBLIC)
            self.assertEqual(fit[e]['uses']['features'],USE)
    def test_scored_cases(self):
        df=pd.read_csv(ROOT/'results/main_performance.csv')
        self.assertTrue((df.alerts<=df.paths*CAP).all())
        self.assertTrue((df.alerts==df.timely+df.late+df.false).all())
        self.assertTrue((df.events==df.timely+df.missed).all())
        self.assertTrue((df.positive_signals<=df.positive_windows).all())
    def test_no_duplication(self):
        a=pd.read_csv(ROOT/'results/audit_openings.csv.gz')
        for _,g in a.groupby(['model','endpoint']):
            self.assertFalse((g.groupby(['branch','parent']).review_day.diff()<=90).any())
    def test_decision_reconstructs_development(self):
        from decision import paired
        f=pd.read_csv(ROOT/'results/main_parents.csv')
        org=pd.read_csv(ROOT/'results/main_contrasts.csv')
        for e in ['pay','sale']:
            d,ok,m=paired(f,e,400,512661)
            self.assertTrue(ok and m<1.5)
            for j,z in enumerate(['cash_vs_basic','equal_volume']):
                q=org[(org.endpoint==e)&(org.contrast==z)]
                np.testing.assert_allclose(np.r_[d[j,0],np.quantile(d[j,1:],[.025,.975])],
                    q[['delta','lo','hi']].to_numpy()[0],atol=1.e-7)
    def test_alternate_exports(self):
        from independent_design import robustness
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)
            prep(tmp,market(12),branches()[5:6],account_path=f/'finance.csv')
            x,y=load(tmp,branches()[5:6])
            robustness(x,y,tmp,'check')
            d=pd.read_csv(f/'finance.csv')
            self.assertEqual(len(d),12*8)
            self.assertTrue((d[d.day==T].stop_day==y['stop']).all())
            a=pd.read_csv(f/'check_robustness.csv')
            self.assertEqual(len(a),30)
            self.assertTrue((a.caught<=a.events).all())
    def test_s2(self):
        a=pd.read_csv(ROOT/'results/legacy_reconciliation.csv')
        self.assertEqual(len(a),560);self.assertEqual(a.max_count_error.max(),0)
if __name__=='__main__':unittest.main()


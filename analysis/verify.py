"""Check the numbers used in the third draft and compare a fresh run, if supplied."""
from pathlib import Path
import sys, json
import numpy as np
import pandas as pd
given = Path(__file__).resolve().parent / 'results'
path = Path(sys.argv[1]) if len(sys.argv) > 1 else given
def read(name):
    return pd.read_csv(path / (name + '.csv'))

pay = read('lead_comparison').iloc[0]
assert (pay.both, pay.pooled_earlier, pay.same, pay.dated_earlier) == (11933, 2199, 9332, 402)
assert (pay.pooled_only, pay.dated_only) == (1072, 5846)
cost = read('payment_costs').set_index('model')
f = cost.loc['uses']
assert (f.hits_first, f.alerts_first, f.false_first, f.first_late) == (3712,10925,7150,63)
saving = cost.loc['pooled_minus_dated']
np.testing.assert_allclose([saving.loss_in_first_window, saving.other_loss, saving.full_loss],
                           [10317.5,12012.3,22329.8])
assert round(100*f.hits_first/(pay.dated_only-pay.pooled_only),1)==77.8
assert round(100*saving.loss_in_first_window/saving.full_loss,1)==46.2
bud = read('budgets').set_index(['endpoint','model'])
for x in bud.itertuples():
    assert x.alerts == x.false + x.late + x.timely
    assert x.events == x.missed + x.timely
    assert np.isclose(x.loss*x.cases,5*x.missed+x.false+.10*x.alerts+.15*x.renew)
a = bud.loc['sale','basic']
b = bud.loc['sale','uses']
assert (a.before_first, b.before_first, a.seven, b.seven) == (1381,3888,1337,3848)
assert (b.timely-a.timely,b.before_first-a.before_first)==(2513,2507)
assert (b.credited_without_forward,b.unmatched_with_forward)==(3004,9676)
for m, count in [('uses',45611), ('basic',39650), ('horizons',26925), ('transferable',37505)]:
    assert bud.loc[('pay',m),'alerts']==count
wait=read('waiting').set_index(['endpoint','policy','model'])
loss = read('loss_intervals').set_index(['design','endpoint','comparison','workload'])
for n,tot,basic,uses,obs,eq in [(0,3752,0,0,.097,.188),(5,3710,0,1476,-.200,-.118),
                               (10,3641,1,1914,-.237,-.157),(20,3623,7,2103,-.258,-.176)]:
    for m,hits in [('basic',basic),('uses',uses)]:
        v=wait.loc['sale','wait'+str(n),m]
        assert (v.events,v.before_first)==(tot,hits)
    for name,expected in [('observed',obs),('equal',eq)]:
        assert round(loss.loc[('twelve_'+str(n),'sale','basic',name),'delta'],3)==expected
for m,work,val in [('horizons','observed',-.489), ('horizons','equal',.150),
                   ('transferable','equal',-.036), ('basic','equal',-.416)]:
    assert round(loss.loc[('original','pay',m,work),'delta'],3)==val
print('Matched warnings, first-put losses, sales timing, cash budgets, and waiting periods agree.')
if path.resolve()!=given:
    for src in sorted(given.iterdir()):
        other=path/src.name
        if src.suffix=='.json':
            assert json.loads(src.read_text())==json.loads(other.read_text()),src.name
        else:
            pd.testing.assert_frame_equal(pd.read_csv(src),pd.read_csv(other),atol=1e-9,rtol=1e-9)
    print('All numerical files agree with the supplied run.')

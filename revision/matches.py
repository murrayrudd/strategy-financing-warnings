"""Match settlement, protection of the reserve and gross exposure in each ordinary market."""
from study import *
out=Path(sys.argv[1])
frame=pd.read_csv(out/'exposure.csv.gz').query('day==273').set_index(['policy','rep','market'])
a=frame.loc['release'];b=frame.loc['last_day'];base=frame.loc['near'];annual=frame.loc['year']
assert (a.issued==b.issued).all() and (a.principal_paid==b.principal_paid).all()
assert (a.stop==0).all() and (b.stop==0).all()
mask=b.btc_sold>0
assert mask.equals(base.stop>0) and mask.equals(a.reserve_usd<b.reserve_usd)
assert (a.btc_sold==0).all() and (b.principal_paid[mask]==1010000000).all()
rows=pd.DataFrame(dict(issued=a.issued,principal=a.principal_paid,transfer=b.reserve_usd-a.reserve_usd,sale=b.btc_sold,change_pct=100*(b.sats/a.sats-1)))
for r in range(1,4):
    z=np.load(out/'blocks'/f'ordinary_{r}_base_0_draw.npz')
    p=list(z['policies']);k=list(z['names'])
    for pol,name in [('last_day','first_firstD_free'),('last_day','first_volumeD_free'),('near','pay_payD_free'),('last_day','pay_payD_free'),('release','pay_payD_free')]:
        x=z['counts'][p.index(pol),0,k.index(name)]
        rows.loc[(r,slice(None)),pol+'_'+name]=x[:,1 if name.startswith('first') else 6]
rows.to_csv(out/'reserve_or_sale.csv',float_format='%.12g')
print(rows[mask].median(),rows[mask].filter(regex='free').sum())
print(rows[mask].sort_values('sale').iloc[194:196].T)
print('Short by threshold:',(rows[mask].sale<8535).sum())

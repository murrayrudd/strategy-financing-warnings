"""Compare raw attempts with the corrected repeat. Preserve every differing earlier file."""
from pathlib import Path
import numpy as np, pandas as pd,json,hashlib,sys
home=Path(__file__).resolve().parent
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def reconcile(out):
    final=home/'final'/'blocks'
    manifest=[];deltas=[];earlier=[]
    for tag in ['trial','repeat','final']:
        root=home/tag
        meta=json.loads((root/'run_status.json').read_text())
        failed={s['block'] for s in meta if s['exit']}
        assert failed==({'cascade_1'} if tag!='final' else set())
        known={s['block']:s['files'] for s in meta}
        assert len(known)==18
        for s in meta:
            assert s['files']==(0 if s['block'] in failed else 29 if s['family']=='contingent' else 35)
            earlier.append(dict(attempt=tag,**s))
        for label,n in known.items():
            for match in sorted(final.glob(label+'_*.csv*')) if n else ():
                p=root/'blocks'/match.name
                if not p.exists():
                    assert not (root/'blocks').exists() or (home/'originals'/tag/match.name).exists() or tag!='final'
                    p=home/'originals'/tag/match.name
                    if not p.exists():p=match
                prev,final_hash=sha(p),sha(match)
                manifest.append(dict(attempt=tag,block=label,file=match.name,sha256=prev,same_bytes=prev==final_hash))
                if prev==final_hash:continue
                a,b=pd.read_csv(p),pd.read_csv(match)
                assert a.shape==b.shape and list(a)==list(b)
                eq=(a==b)|(a.isna()&b.isna())
                for col in a.columns[~eq.all()]:
                    sel=~eq[col];num=pd.api.types.is_numeric_dtype(a[col])
                    changes=b.loc[sel,col].astype(float)-a.loc[sel,col].astype(float) if num else None
                    deltas.append(dict(attempt=tag,block=label,file=match.name,column=col,changed_rows=int(sel.sum()),
                        max_abs=float(changes.abs().max()) if num else np.nan))
                if 'performance' in p.name:
                    for col in ['timely','events','alerts','missed','renew','late','false','loss_per_path']:
                        assert eq[col].all(),(p.name,col)
                if 'contrasts' in p.name:
                    for col in ['delta','lo','hi','A_loss','B_loss']:assert eq.loc[a.contrast!='frozen_mix',col].all()
    m=pd.DataFrame(manifest)
    assert list(m.groupby('attempt',sort=False).size())==[577,577,612]
    assert m[m.attempt=='repeat'].same_bytes.all()
    stats=pd.DataFrame(deltas)
    m.to_csv(out/'attempt_files.csv',index=False);stats.to_csv(out/'changed_fields.csv',index=False)
    pd.DataFrame(earlier).to_csv(out/'attempts.csv',index=False)
    print('Files matching final run');print(m.groupby('attempt').same_bytes.agg(['sum','size']))
    qty=[];zero=[]
    for log in sorted((home/'final/logs').glob('*.txt')):
        assert not any(k in log.read_text() for k in ['Error','RuntimeWarning','Traceback'])
        for row in log.read_text().splitlines():
            if row.startswith('CLIP '):
                _,q,p,d,coin,c=row.split()
                qty.append((log.stem,q,int(p),d,float(coin),float(c)))
            if row.startswith('ZERO '):
                _,q,p,lag,d,active=row.split()
                zero.append((log.stem,q,int(p),int(lag),d,int(active)))
    clips=pd.DataFrame(qty,columns=['block','policy','parent','date','btc_overage','gross_cents'])
    counts=clips.value_counts()
    assert counts.min()==counts.max()==3
    k=clips.drop_duplicates()
    assert k.gross_cents.max()<=.50002
    k.to_csv(out/'quantity_checks.csv',index=False)
    z=pd.DataFrame(zero,columns=['block','policy','parent','lag_days','date','live'])
    assert len(z)==39 and len(z[['block','policy','parent']].drop_duplicates())==1
    z.to_csv(out/'empty_balances.csv',index=False)
    print('Capped orders',len(k),'maximum gross cents',k.gross_cents.max())
if __name__=='__main__':reconcile(Path(sys.argv[1]) if len(sys.argv)>1 else home/'summary')

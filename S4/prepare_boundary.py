"""Add the zero inventory boundary after the inventory correction."""
from pathlib import Path
from hashlib import sha256
import shutil,difflib
root=Path(__file__).resolve().parent
source=root/'corrected';dest=root/'boundary'
old_lock='d3940a99bcc3a10fee3ada2e23a3034135065b7687aadcfe68ff3b9c4d0cb0ce'
def digest(p):return sha256(p.read_bytes()).hexdigest()
if digest(source/'LOCK.sha256')!=old_lock:raise ValueError('Unexpected source')
if dest.exists():raise FileExistsError('Boundary correction present')
shutil.copytree(source,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
a=(source/'panel.py').read_text()
b=a.replace('        hold=q.initial_btc-z[r]\n','''        hold=q.initial_btc-z[r]
        # Keep the reported balance. Only the divisor in three features needs a finite limit.
        assert np.all(hold>=0)
        divisor=np.where(hold>0,hold,1.e-8)
        for j in np.flatnonzero(hold==0):
            print('ZERO',q.name,int(p['ids'][j]),int(lag),mark_time(d),int(v['stop'][j]==0 or v['stop'][j]>d),flush=True)
''').replace('/hold*100','/divisor*100').replace('.999*hold)*100','.999*divisor)*100')
b=b.replace("    base=den[DATES]","""    # A percentage of empty holdings cannot identify a new gross sale.
    assert np.all(den>=0)
    base=den[DATES]""").replace('hits=(a>=.01*base)&live','hits=(base>0)&(a>=.01*base)&live')
b=b.replace('above=(z[d]-z[b]>=.01*den[b])','above=(den[b]>0)&(z[d]-z[b]>=.01*den[b])')
for scale in ('.005','.02','.05'):b=b.replace('(a>='+scale+'*base)&live','(base>0)&(a>='+scale+'*base)&live')
b=b.replace('=live&ok&((z[np.minimum','=live&ok&(base>0)&((z[np.minimum')
assert b.count('(base>0)')==5 and b.count('divisor')==5
(dest/'panel.py').write_text(b)
(root/'zero.patch').write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='corrected/panel.py',tofile='boundary/panel.py')))
s=(source/'LOCK.sha256').read_text().replace(digest(source/'panel.py')+'  panel.py',digest(dest/'panel.py')+'  panel.py')
(dest/'LOCK.sha256').write_text(s)
pin=digest(dest/'LOCK.sha256')
assert pin!=old_lock
for row in s.splitlines():
    sig,path=row.split('  ',1)
    assert digest(dest/path)==sig
    if path!='panel.py':assert digest(source/path)==sig
launch=(root/'run_corrected.py').read_text().replace("root/'corrected'","root/'boundary'").replace(old_lock,pin).replace('Step 4 inventory correction','Step 4 inventory and zero boundary correction')
(root/'run_final.py').write_text(launch)
print('Final lock',pin)

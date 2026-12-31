"""Derive the inventory-only correction separately. Never change the original files."""
from pathlib import Path
from hashlib import sha256
import shutil,difflib
root=Path(__file__).resolve().parent
source=root/'frozen'
dest=root/'corrected'
old_lock='92764083bb55b514854b8c8662af0cc98eec8671bc6d88e715f10439904e21a3'
def digest(p):return sha256(p.read_bytes()).hexdigest()
if digest(source/'LOCK.sha256')!=old_lock:raise ValueError('Bad initial checksum')
if dest.exists():raise FileExistsError('Already derived. Use the existing correction.')
shutil.copytree(source,dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
a=(source/'engine.py').read_text()
match='        coins=gross/(100*px)\n'
assert a.count(match)==1
b=a.replace(match,match+'''        # Step 4 numerical correction. Enforce both physical limits at delivery.
        limit=np.minimum(100000.,pos(q.initial_btc-sold))
        clip=coins>limit
        if clip.any():
            for j in np.flatnonzero(clip):
                print('CLIP',q.name,int(tape['ids'][j]),mark_time(d),
                      float(coins[j]-limit[j]),float((coins[j]-limit[j])*px[j]*100),flush=True)
            coins=np.minimum(coins,limit)
            assert np.array_equal(rate100(coins[clip]*100*px[clip]),gross[clip])
''')
(dest/'engine.py').write_text(b)
(root/'inventory.patch').write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='frozen/engine.py',tofile='corrected/engine.py')))
s=(source/'LOCK.sha256').read_text().replace(digest(source/'engine.py')+'  engine.py',digest(dest/'engine.py')+'  engine.py')
(dest/'LOCK.sha256').write_text(s)
pin=digest(dest/'LOCK.sha256')
assert pin!=old_lock
for row in s.splitlines():
    sig,path=row.split('  ',1)
    assert digest(dest/path)==sig
    if path!='engine.py':assert digest(source/path)==sig
launch=(root/'run_blocks.py').read_text().replace("root/'frozen'","root/'corrected'").replace(old_lock,pin).replace('unmodified Step 3 executable','Step 4 inventory correction')
(root/'run_corrected.py').write_text(launch)
print('Separate corrected lock',pin)

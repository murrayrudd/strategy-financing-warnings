"""Check every recorded attempt, the three locks and the frozen decision algorithm."""
import os,sys,hashlib,tempfile
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/'boundary'))
from decision import assess
from independent_design import verify_lock
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def manifest(name,dir):
    for row in (dir/name).read_text().splitlines():
        s,rel=row.split('  ',1)
        assert digest(dir/rel)==s,rel
if __name__=='__main__':
    manifest('SHA256SUMS',base)
    for tag,pin in [('frozen','92764083bb55b514854b8c8662af0cc98eec8671bc6d88e715f10439904e21a3'),
                  ('corrected','d3940a99bcc3a10fee3ada2e23a3034135065b7687aadcfe68ff3b9c4d0cb0ce'),
                  ('boundary','b154dc15eb0445d9c92123178441f5ddf6559253c7df29d06dc6ffbabfaa842f')]:
        assert digest(base/tag/'LOCK.sha256')==pin
        manifest('LOCK.sha256',base/tag)
    verify_lock()
    data=pd.read_csv(base/'summary/attempt_files.csv')
    assert len(data)==1766
    for x in data.itertuples():
        p=base/'final'/'blocks'/x.file if x.same_bytes else base/'originals'/x.attempt/x.file
        assert digest(p)==x.sha256,p
    saved=pd.read_csv(base/'final/blocks/decisions.csv')
    com=assess(base/'final/blocks')
    assert len(com)==36 and (com.status==saved.status).all()
    for k in ['lo','hi','loss_delta','equal_delta','equal_lo','equal_hi','max_drop_delta','max_workload','worst_against_naive']:
        np.testing.assert_allclose(com[k],saved[k],atol=1.e-7,equal_nan=True)
    print('Verified manifests, three locks, all 1,766 file records, 36 paired decisions and intervals.')

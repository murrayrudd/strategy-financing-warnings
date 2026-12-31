"""Rebuild development evidence in a fresh folder. Independent experiments are excluded."""
import os,sys,subprocess,tempfile,hashlib,json,gzip,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def command(name,*arg):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
             NUMEXPR_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    subprocess.run([sys.executable,'-u',str(ROOT/(name+'.py'))]+[str(v) for v in arg],cwd=ROOT,check=True,env=env)
def digest(p):
    with (gzip.open(p,'rb') if p.suffix=='.gz' else p.open('rb')) as h:
        return hashlib.file_digest(h,'sha256').hexdigest()
def check_archive():
    if (ROOT/'SHA256SUMS').is_file():
        for row in (ROOT/'SHA256SUMS').read_text().splitlines():
            sig,name=row.split('  ',1)
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sig:raise ValueError('Hash mismatch '+name)
def main():
    check_archive()
    with tempfile.TemporaryDirectory() as folder:
        f=Path(folder);z=f/'results';d=f/'dev'
        z.mkdir()
        command('generate',d,'--report',z)
        command('generate',str(d)+'7','--lag','7')
        command('generate',str(d)+'14','--lag','14')
        command('legacy_check',z)
        command('models',d,z)
        command('scoring',d,z)
        command('evaluate',d,z)
        command('challenges',d,z)
        command('primary',d,z)
        command('information',d,z)
        command('addenda',d,f/'addenda')
        for path in sorted((ROOT/'addenda').glob('*.csv')):
            if digest(path)!=digest(f/'addenda'/path.name):raise AssertionError('Recheck '+path.name)
        print('Matched all supplemental development summaries.')
        dates=sorted(p.name for p in z.iterdir())
        assert dates==sorted(p.name for p in (ROOT/'results').iterdir())
        mismatch=[p for p in dates if digest(z/p)!=digest(ROOT/'results'/p)]
        if mismatch:raise AssertionError('Check numerical environment for differences in '+repr(mismatch))
        print('Identical contents for all',len(dates),'development result files.',flush=True)
if __name__=='__main__':main()


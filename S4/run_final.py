"""Run each registered experiment once using the Step 4 inventory and zero boundary correction."""
from pathlib import Path
import concurrent.futures as futures, os,sys,time,subprocess,json,hashlib
root=Path(__file__).resolve().parent
bound=root/'boundary'
PIN='b154dc15eb0445d9c92123178441f5ddf6559253c7df29d06dc6ffbabfaa842f'
if hashlib.sha256((bound/'LOCK.sha256').read_bytes()).hexdigest()!=PIN:raise RuntimeError('Unexpected lock digest')
for s in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS']:
    os.environ[s]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
sys.path.insert(0,str(bound))
def execute_one(i,target):
    from independent_design import verify_lock,execute,register
    verify_lock()
    execute(register()[i],target)
def main(target,workers):
    from independent_design import verify_lock,register
    verify_lock()
    sp=register()
    if len(sp)!=18 or sum(s['n'] for s in sp)!=10500:raise ValueError('Registry mismatch')
    target=target.resolve()
    if target.exists():raise FileExistsError('Choose an empty new destination. No replacement permitted.')
    target.mkdir(parents=True)
    logs=target/'logs';logs.mkdir()
    raw=target/'blocks';raw.mkdir()
    start=time.monotonic()
    def worker(i):
        s=sp[i]
        name=s['family']+'_'+str(s['replicate'])
        t=time.monotonic()
        print('BEGIN',name,round(t-start,1),flush=True)
        with (logs/(name+'.txt')).open('x') as f:
            code=subprocess.run([sys.executable,'-B','-u',str(Path(__file__).resolve()),'--block',str(i),str(raw)],stdout=f,stderr=subprocess.STDOUT).returncode
        elapsed=time.monotonic()-t
        print('END',name,'exit',code,round(elapsed,1),flush=True)
        return {**s,'block':name,'exit':code,'elapsed_s':round(elapsed,2),'files':len(list(raw.glob(name+'_*.csv*')))}
    order=[r*3+j for j in range(3) for r in range(6)]
    with futures.ThreadPoolExecutor(max_workers=workers) as pool:
        state=list(pool.map(worker,order))
    (target/'run_status.json').write_text(json.dumps(state,indent=2)+'\n')
    verify_lock()
    if any(x['exit']!=0 for x in state):raise RuntimeError('Incomplete blocks. Preserve first results and diagnose.')
    from decision import assess,table
    table(raw/'decisions.csv',assess(raw))
    print('ALL BLOCKS AND DECISION TABLE COMPLETE, seconds',round(time.monotonic()-start,1))
if __name__=='__main__':
    if sys.argv[1]=='--block':execute_one(int(sys.argv[2]),sys.argv[3])
    else:main(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 2)

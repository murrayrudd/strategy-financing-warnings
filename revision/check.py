"""Verify the extension, its controlled inputs, arithmetic and optional numerical rerun."""
from study import check, HERE, ROOT, m
from pathlib import Path
import sys
import hashlib
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
check()
for name in ['revision/LOCK.sha256','revision/PLAN.sha256','revision/FILES.sha256']:
    checks=(ROOT/name).read_text().splitlines()
    for line in checks:
        expected,file=line.split('  ',1)
        if digest(ROOT/file)!=expected:raise ValueError('Digest mismatch '+file)
    print('Verified',name,len(checks),'entries')
if len(sys.argv)>1:
    base=HERE/'results'
    test=Path(sys.argv[1])
    entries=[p.relative_to(base) for p in base.rglob('*') if p.is_file()]
    bad=[str(p) for p in entries if not (test/p).is_file() or digest(test/p)!=digest(base/p)]
    if bad:raise ValueError('Compare rerun files: '+', '.join(bad))
    print('Numerical replay matches',len(entries),'files')

"""Reassemble the original development audit and validate a fresh checkout (Python 3.12)."""
import hashlib
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile

BASE = Path(__file__).resolve().parent
AUDIT = Path('S3/results/audit_public.csv.gz')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def manifest(directory):
    for line in (directory / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        expected, filename = line.split('  ', 1)
        yield directory / filename, expected


def restore():
    target = BASE / AUDIT
    if target.exists():
        return
    expected = dict(manifest(BASE / 'S3'))[target]
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        with temp.open('wb') as out:
            for i in range(1, 16):
                part = BASE / 'archive' / f'{target.name}.part-{i:02d}'
                with part.open('rb') as section:
                    shutil.copyfileobj(section, out)
        if digest(temp) != expected:
            raise ValueError('The assembled development audit failed its original checksum.')
        if target.exists():
            raise FileExistsError(target)
        temp.replace(target)
        print('Restored', AUDIT)
    finally:
        temp.unlink(missing_ok=True)


def check(directory):
    count = 0
    for path, expected in manifest(directory):
        if digest(path) != expected:
            raise ValueError(f'Checksum mismatch for {path.relative_to(BASE)}')
        count += 1
    print(f'{directory.relative_to(BASE)} verified {count} files.')


if __name__ == '__main__':
    check(BASE)
    restore()
    for stage in ('S1', 'S3', 'S4'):
        check(BASE / stage)

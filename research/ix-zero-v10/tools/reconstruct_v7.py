"""Restore the exact published v7 source/evidence inventory before historical checks."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1];B=ROOT/'results/v8_baseline'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory():
    m=B/'MANIFEST-v7.0.0.sha256';p=json.loads((B/'provenance.json').read_bytes())
    if sha(m)!=p['manifest_sha256']:raise ValueError('v7 manifest identity')
    changed=set(p['changed_paths']);entries={}
    for row in m.read_text(encoding='utf-8').splitlines():
        h,n=row[:64],row[66:];rel=PurePosixPath(n)
        if row[64:66]!='  ' or rel.is_absolute() or '..' in rel.parts or '\\' in n or ':' in n or rel.as_posix()!=n or n in entries:raise ValueError('unsafe v7 inventory path')
        source=B/'originals'/n if n in changed else ROOT/n
        if not source.is_file() or source.is_symlink() or sha(source)!=h:raise ValueError('v7 original mismatch: '+n)
        entries[n]=source
    if len(entries)!=761 or not changed<=set(entries):raise ValueError('v7 inventory count')
    return entries

def restore(dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    for n,source in inventory().items():
        p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,p)
    shutil.copyfile(B/'MANIFEST-v7.0.0.sha256',dest/'MANIFEST.sha256')
    return dest

def verify():
    with tempfile.TemporaryDirectory(prefix='ix-zero-v7-') as d:
        dest=restore(Path(d)/'v7')
        for path in ('verify_release.py','verify_v7_evidence.py','verify_grounding_evidence.py','verify_continuous_evidence.py'):
            subprocess.run([sys.executable,'tools/'+path],cwd=dest,check=True)
    print('Published v7 baseline: 761 original manifest entries recoverable and historical verifiers passed.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--out');g.add_argument('--verify',action='store_true');a=p.parse_args();verify() if a.verify else restore(a.out)

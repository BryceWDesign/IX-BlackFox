"""Restore the published v9 byte inventory without mutating the v10 tree."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'results/v10_baseline'


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def inventory():
    m=BASE/'MANIFEST-v9.0.0.sha256';meta=json.loads((BASE/'provenance.json').read_bytes())
    if sha(m)!=meta['manifest_sha256']:raise ValueError('v9 manifest identity')
    changed=set(meta['changed_paths']);out={}
    for row in m.read_text(encoding='utf-8').splitlines():
        match=re.fullmatch(r'([0-9a-f]{64})  (.+)',row)
        if match is None:raise ValueError('malformed v9 entry')
        h,n=match.groups();p=PurePosixPath(n)
        if p.is_absolute() or '..' in p.parts or '\\' in n or ':' in n or p.as_posix()!=n or n in out or n=='MANIFEST.sha256':raise ValueError('unsafe v9 entry')
        home=BASE/'originals' if n in changed else ROOT;src=home/n
        if not src.is_file() or src.is_symlink() or not src.resolve().is_relative_to(home.resolve()) or sha(src)!=h:raise ValueError('v9 parent mismatch: '+n)
        out[n]=src
    if len(out)!=1086 or len(out)!=meta['manifest_entries'] or not changed<=set(out):raise ValueError('v9 inventory size')
    return out


def restore(dest):
    rows=inventory();dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    for n,src in rows.items():
        p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,p)
    shutil.copyfile(BASE/'MANIFEST-v9.0.0.sha256',dest/'MANIFEST.sha256')
    return dest


def ancestors():
    # Older checks expect the v9 metadata bytes, so run on restored v9 instead
    # of editing earlier manifests or weakening their acceptance conditions.
    with tempfile.TemporaryDirectory(prefix='ix-zero-v9-') as td:
        dest=restore(Path(td)/'v9')
        for cmd in (['tools/verify_release.py'],['tools/verify_stage1_parent.py'],['tools/verify_stage2_parent.py'],['tools/verify_stage3_parent.py'],['tools/verify_stage4_parent.py'],['tools/reconstruct_v8.py','--verify']):
            subprocess.run([sys.executable,'-B',*cmd],cwd=dest,check=True)
    print('All v9 historical parent verification gates passed on exact restored v9.')

if __name__=='__main__':
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--verify',action='store_true');g.add_argument('--out',type=Path);g.add_argument('--ancestors',action='store_true');a=p.parse_args()
    if a.out:restore(a.out)
    elif a.ancestors:ancestors()
    else:inventory()
    print('Original v9.0.0: 1086 manifest entries byte-recoverable.')

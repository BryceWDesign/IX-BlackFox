"""Recover the exact v10 M1 file inventory without modifying current files."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath
import re
import shutil

ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'results/v10_m2/parent'

def sha(path):
    with path.open('rb') as f:return file_digest(f,'sha256').hexdigest()

def inventory():
    manifest=BASE/'MANIFEST-milestone1.sha256';meta=json.loads((BASE/'provenance.json').read_bytes());changed=set(meta['changed_paths']);out={}
    if sha(manifest)!=meta['manifest_sha256']:raise ValueError('parent manifest mismatch')
    for row in manifest.read_text(encoding='utf-8').splitlines():
        match=re.fullmatch(r'([0-9a-f]{64})  (.+)',row)
        if not match:raise ValueError('malformed parent manifest')
        h,name=match.groups();rel=PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or '\\' in name or ':' in name or rel.as_posix()!=name or name in out or name=='MANIFEST.sha256':raise ValueError('unsafe parent path')
        home=BASE/'originals' if name in changed else ROOT;src=home/name
        if not src.is_file() or src.is_symlink() or not src.resolve().is_relative_to(home.resolve()) or sha(src)!=h:raise ValueError('parent mismatch '+name)
        out[name]=src
    if len(out)!=1130 or len(out)!=meta['manifest_entries'] or not changed<=set(out):raise ValueError('parent inventory size')
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);a=p.parse_args();rows=inventory()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        for n,src in rows.items():
            dest=a.out/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
        shutil.copyfile(BASE/'MANIFEST-milestone1.sha256',a.out/'MANIFEST.sha256')
    print(f'v10.0.0 Milestone 1: {len(rows)} manifest entries byte-recoverable.')

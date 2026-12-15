"""Verify or reconstruct the original uploaded v8 source and evidence tree."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'results/v9_baseline'

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def inventory():
    manifest=BASE/'MANIFEST-v8.0.0.sha256';meta=json.loads((BASE/'provenance.json').read_bytes())
    if sha(manifest)!=meta['manifest_sha256']:raise ValueError('manifest identity mismatch')
    changed=set(meta['changed_paths']);out={}
    for row in manifest.read_text(encoding='utf-8').splitlines():
        digest,name=row[:64],row[66:];rel=PurePosixPath(name)
        if row[64:66]!='  ' or rel.is_absolute() or '..' in rel.parts or ':' in name or '\\' in name or rel.as_posix()!=name or name in out:raise ValueError('unsafe path')
        p=BASE/'originals'/name if name in changed else ROOT/name
        if not p.is_file() or p.is_symlink() or sha(p)!=digest:raise ValueError('original mismatch: '+name)
        out[name]=p
    if len(out)!=828 or not changed<=set(out):raise ValueError('inventory count')
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--verify',action='store_true');group.add_argument('--out',type=Path);args=parser.parse_args();entries=inventory()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        for name,source in entries.items():
            dest=args.out/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
        shutil.copyfile(BASE/'MANIFEST-v8.0.0.sha256',args.out/'MANIFEST.sha256')
    print('Original v8.0.0: 828 manifest entries byte-recoverable.')
if __name__=='__main__':main()

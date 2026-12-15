"""Verify and optionally reconstruct the exact prior unpublished v7 tree."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'results/v7_grounding_baseline'
EXPECTED_CHANGED={'.github/workflows/ci.yml','README.md','docs/RELEASE_VALIDATION.md','pyproject.toml','results/README.md'}

def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def inventory():
    manifest=BASE/'MANIFEST-pre-grounding.sha256';info=json.loads((BASE/'provenance.json').read_bytes())
    if sha(manifest)!=info['manifest_sha256'] or set(info['changed_paths'])!=EXPECTED_CHANGED:raise ValueError('prior manifest provenance')
    entries={}
    for row in manifest.read_text(encoding='utf-8').splitlines():
        h,n=row[:64],row[66:];path=PurePosixPath(n)
        if row[64:66]!='  ' or len(h)!=64 or path.is_absolute() or '..' in path.parts or '\\' in n or ':' in n or path.as_posix()!=n or n in entries or n=='MANIFEST.sha256':raise ValueError('unsafe prior inventory')
        source=(BASE/'originals'/n) if n in EXPECTED_CHANGED else ROOT/n
        if sha(source)!=h:raise ValueError('prior file changed or missing: '+n)
        entries[n]=source
    if len(entries)!=652 or len(entries)!=info['entries']:raise ValueError('prior file count')
    return entries,manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args();entries,manifest=inventory()
    if a.out:
        dest=a.out.resolve();dest.mkdir(parents=True,exist_ok=False)
        for n,source in entries.items():
            path=dest/n;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,path)
        shutil.copyfile(manifest,dest/'MANIFEST.sha256')
        print('Reconstructed prior tree:',dest)
    print('Pre-grounding v7 inventory verified:',len(entries),'entries')

if __name__=='__main__':main()

"""Verify the packaged release's byte manifest and release-specific version."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys
import tomllib


def verify(root):
    root=Path(root).resolve();manifest=root/'MANIFEST.sha256';seen=set();errors=[]
    for number,line in enumerate(manifest.read_text(encoding='utf-8').splitlines(),1):
        m=re.fullmatch(r'([0-9a-f]{64})  (.+)',line)
        if not m:errors.append(f'line {number}: malformed manifest');continue
        expected,name=m.groups();rel=PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or '\\' in name or ':' in name or rel.as_posix()!=name or name=='MANIFEST.sha256' or name in seen:
            errors.append(f'line {number}: unsafe or duplicate path');continue
        seen.add(name);path=root.joinpath(*rel.parts)
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):errors.append(f'{name}: missing or unsafe');continue
        with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        if actual!=expected:errors.append(f'{name}: SHA-256 mismatch')
    if not seen:errors.append('empty manifest')
    required={'README.md','LICENSE','LICENSE-COMPONENTS.md','pyproject.toml','ix_zero/__init__.py','.github/workflows/ci.yml','tools/verify_release.py'}
    if required-seen:errors.append('missing required manifest entries: '+', '.join(sorted(required-seen)))
    version=tomllib.loads((root/'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    init=(root/'ix_zero/__init__.py').read_text(encoding='utf-8')
    if not re.search(r"__version__\s*=\s*['\"]"+re.escape(version)+r"['\"]",init):errors.append('package version mismatch')
    if not (root/'LICENSE-COMPONENTS.md').read_text(encoding='utf-8').startswith(f'# Component licensing addendum for IX-Zero v{version}\n'):errors.append('component license version mismatch')
    return len(seen),version,errors


def main():
    count,version,errors=verify(Path(__file__).resolve().parents[1]);print(f'IX-Zero {version}: {count} manifest entries checked; {len(errors)} errors')
    for e in errors:print(e,file=sys.stderr)
    if errors:raise SystemExit(1)

if __name__=='__main__':main()

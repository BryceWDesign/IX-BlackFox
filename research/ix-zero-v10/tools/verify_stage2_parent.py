"""Verify all Stage 2 manifest entries, using retained originals for edits."""
import hashlib
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'results/v9_stage3/parent'


def main():
    manifest = BASE / 'MANIFEST-stage2.sha256'
    meta = json.loads((BASE / 'provenance.json').read_bytes())
    if hashlib.sha256(manifest.read_bytes()).hexdigest() != meta['manifest_sha256']:
        raise ValueError('parent manifest identity mismatch')
    changed = set(meta['changed_paths'])
    seen = set()
    for line in manifest.read_text(encoding='utf-8').splitlines():
        digest, name = line[:64], line[66:]
        rel = PurePosixPath(name)
        if line[64:66] != '  ' or rel.is_absolute() or '..' in rel.parts or '\\' in name or ':' in name or rel.as_posix() != name or name in seen:
            raise ValueError('invalid parent manifest entry')
        seen.add(name)
        path = (BASE / 'originals' if name in changed else ROOT) / name
        if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('parent mismatch: ' + name)
    if len(seen) != meta['manifest_entries'] or not changed <= seen:
        raise ValueError('parent inventory count mismatch')
    print(f'Stage 2 parent: {len(seen)} manifest entries byte-recoverable.')


if __name__ == '__main__':
    main()

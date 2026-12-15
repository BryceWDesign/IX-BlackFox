"""Verify wheel payload, metadata, RECORD and licenses against a release tree."""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import zipfile
from email.parser import BytesParser
from pathlib import Path

from audit_wave20_release import MANIFEST, _manifest, _safe_path


def verify_wheel(root: Path, wheel: Path) -> int:
    entries = _manifest((root / MANIFEST).read_bytes())
    expected = {name.removeprefix('src/'): value for name, value in entries.items()
                if name.startswith(('src/ix_blackfox/', 'src/ix_zero/'))}
    prefix = 'ix_blackfox-0.8.0.dist-info/'
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        for name in names:
            _safe_path(name)
        if len(names) != len(set(names)) or {name for name in names if not name.startswith(prefix)} != set(expected):
            raise ValueError('wheel package inventory mismatch')
        record_name = prefix + 'RECORD'
        rows = list(csv.reader(io.StringIO(archive.read(record_name).decode('utf-8'))))
        if (any(len(row) != 3 for row in rows) or len(rows) != len(names)
                or {row[0] for row in rows} != set(names)):
            raise ValueError('wheel RECORD inventory mismatch')
        for name, hash_value, size in rows:
            if name == record_name:
                if hash_value or size:
                    raise ValueError('invalid wheel RECORD self-entry')
                continue
            data = archive.read(name)
            binary = hashlib.sha256(data).digest()
            encoded = base64.urlsafe_b64encode(binary).decode('ascii').rstrip('=')
            if hash_value != 'sha256=' + encoded or size != str(len(data)):
                raise ValueError(f'wheel RECORD digest mismatch: {name}')
            if name in expected and binary.hex() != expected[name]:
                raise ValueError(f'wheel source digest mismatch: {name}')
        metadata = BytesParser().parsebytes(archive.read(prefix + 'METADATA'))
        if (metadata['Name'] != 'ix-blackfox' or metadata['Version'] != '0.8.0'
                or metadata['Requires-Python'] != '>=3.11'
                or 'IX-BlackFox Source-Available Commercial License v2.0' not in str(metadata['License'])
                or any('OSI Approved' in item for item in metadata.get_all('Classifier', []))):
            raise ValueError('wheel package metadata mismatch')
        # Setuptools versions place top-level notices under dist-info/licenses
        # or directly under dist-info. Require the current license and component grant bytes.
        for notice in ('LICENSE', 'NOTICE.md', 'LICENSE-COMPONENTS.md', 'LICENSE-APACHE-2.0.txt'):
            candidates = [name for name in names if name in (prefix + notice, prefix + 'licenses/' + notice)]
            if len(candidates) != 1 or hashlib.sha256(archive.read(candidates[0])).hexdigest() != entries[notice]:
                raise ValueError(f'wheel license or notice mismatch: {notice}')
        if b'blackfox = ix_blackfox.interface.cli:main' not in archive.read(prefix + 'entry_points.txt'):
            raise ValueError('wheel entry point mismatch')
    return len(expected)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--wheel', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps({'verified_payload_files': verify_wheel(args.root, args.wheel),
                      'record_verified': True, 'authorization': False}, sort_keys=True))


if __name__ == '__main__':
    main()

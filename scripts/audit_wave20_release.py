"""Verify a Wave 20 release inventory and its retained evidence.

The manifest proves byte consistency, not publisher identity. Obtain the ZIP
checksum from a trusted channel before inspecting an untrusted distribution.
This program never extracts ZIP members or executes code from a ZIP.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import subprocess
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath
from typing import BinaryIO

MANIFEST = 'FILE_MANIFEST.json'
MAX_MANIFEST = 4 * 1024 * 1024
MAX_FILES = 10000


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for name, value in pairs:
        if name in result:
            raise ValueError('duplicate manifest key')
        result[name] = value
    return result


def _safe_path(name: str) -> None:
    path = PurePosixPath(name)
    if (not name or not name.isascii() or '\\' in name or ':' in name
            or path.is_absolute() or path.as_posix() != name
            or any(part in ('.', '..') or part.endswith(('.', ' '))
                   or any(ord(c) < 32 or c in '<>"|?*' for c in part)
                   for part in path.parts)):
        raise ValueError(f'unsafe release path: {name!r}')
    reserved = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)),
                *(f'LPT{i}' for i in range(1, 10))}
    if any(part.split('.')[0].upper() in reserved for part in path.parts):
        raise ValueError(f'nonportable release path: {name!r}')


def _manifest(raw: bytes) -> dict[str, str]:
    if len(raw) > MAX_MANIFEST:
        raise ValueError('manifest too large')
    data = json.loads(raw, object_pairs_hook=_unique_object)
    if (not isinstance(data, dict) or set(data) != {'schema_version', 'file_count', 'sha256'}
            or type(data['schema_version']) is not int or data['schema_version'] != 1
            or type(data['file_count']) is not int or not isinstance(data['sha256'], dict)
            or not 1 <= data['file_count'] == len(data['sha256']) <= MAX_FILES):
        raise ValueError('invalid manifest schema or count')
    entries: dict[str, str] = {}
    folded = {MANIFEST.casefold()}
    for name, value in data['sha256'].items():
        _safe_path(name)
        if name.casefold() in folded or not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
            raise ValueError(f'invalid or conflicting manifest entry: {name}')
        folded.add(name.casefold())
        entries[name] = value
    return entries


def _hash(stream: BinaryIO) -> str:
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def _check(entries: dict[str, str], inventory: Iterable[str],
           opener: Callable[[str], BinaryIO]) -> int:
    actual = list(inventory)
    if len(actual) != len(set(actual)) or set(actual) != set(entries) | {MANIFEST}:
        raise ValueError('release inventory differs from manifest (missing, extra or duplicate paths)')
    for name, expected in entries.items():
        with opener(name) as stream:
            if _hash(stream) != expected:
                raise ValueError(f'digest mismatch: {name}')
    return len(entries)


def verify_zip(path: Path) -> int:
    """Exact inventory, portable paths, no links, streamed digest/CRC checks."""
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if not 2 <= len(members) <= MAX_FILES + 1:
            raise ValueError('invalid ZIP member count')
        for member in members:
            _safe_path(member.orig_filename)
            mode = stat.S_IFMT(member.external_attr >> 16)
            if member.is_dir() or mode not in (0, stat.S_IFREG) or member.flag_bits & 1:
                raise ValueError('nonregular or encrypted ZIP member')
        roots = {member.filename.split('/')[0] for member in members}
        if len(roots) != 1 or any('/' not in member.filename for member in members):
            raise ValueError('ZIP requires one top-level directory')
        prefix = roots.pop() + '/'
        with archive.open(prefix + MANIFEST) as stream:
            entries = _manifest(stream.read(MAX_MANIFEST + 1))
        return _check(entries, (m.filename[len(prefix):] for m in members),
                      lambda name: archive.open(prefix + name))


def verify_tree(root: Path, *, tracked: bool = False) -> int:
    """Verify files; with --tracked also check exact Git index inventory.

    Default tree mode checks the manifest's named files only, allowing local
    test/build outputs. Exact ZIP mode never permits extra members.
    """
    root = root.resolve()

    def opener(name: str) -> BinaryIO:
        path = root / name
        if any(p.is_symlink() for p in (path, *path.parents) if p != root and root in p.parents):
            raise ValueError(f'linked release path: {name}')
        if not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError(f'missing or unsafe release file: {name}')
        return path.open('rb')

    with opener(MANIFEST) as stream:
        entries = _manifest(stream.read(MAX_MANIFEST + 1))
    if tracked:
        result = subprocess.run(['git', 'ls-files', '-z'], cwd=root, check=True, capture_output=True)
        inventory = result.stdout.decode('utf-8').split('\0')[:-1]
    else:
        inventory = [MANIFEST, *entries]
    return _check(entries, inventory, opener)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--zip', type=Path)
    source.add_argument('--root', type=Path)
    parser.add_argument('--tracked', action='store_true')
    args = parser.parse_args()
    if args.zip is not None:
        if args.tracked:
            parser.error('--tracked requires --root')
        count = verify_zip(args.zip)
        mode = 'exact ZIP inventory'
    else:
        count = verify_tree(args.root, tracked=args.tracked)
        mode = 'exact tracked inventory' if args.tracked else 'manifest-named tree files'
    print(json.dumps({'verified_files': count, 'mode': mode,
                      'publisher_authenticated': False, 'authorization': False}, sort_keys=True))


if __name__ == '__main__':
    main()

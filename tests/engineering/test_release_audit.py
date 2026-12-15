from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from copy import deepcopy
from pathlib import Path

import pytest
from examples.wave20.verify_design_campaign import verify
from scripts.audit_wave20_release import verify_tree, verify_zip


def inventory() -> dict[str, object]:
    return {'schema_version': 1, 'file_count': 1, 'sha256': {'payload.txt': hashlib.sha256(b'good').hexdigest()}}


def make_zip(path: Path, manifest: str, *, payload: bytes = b'good', extra: str | None = None) -> None:
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('release/FILE_MANIFEST.json', manifest)
        archive.writestr('release/payload.txt', payload)
        if extra is not None:
            info = zipfile.ZipInfo(extra)
            info.filename = extra
            archive.writestr(info, b'extra')


def test_exact_zip_integrity_and_extra_members(tmp_path: Path) -> None:
    archive = tmp_path / 'release.zip'
    manifest = json.dumps(inventory())
    make_zip(archive, manifest)
    assert verify_zip(archive) == 1
    make_zip(archive, manifest, payload=b'changed')
    with pytest.raises(ValueError, match='digest mismatch'):
        verify_zip(archive)
    make_zip(archive, manifest, extra='release/extra.txt')
    with pytest.raises(ValueError, match='inventory'):
        verify_zip(archive)


@pytest.mark.parametrize('path', ['release/../escape', 'release/CON.txt', 'release/C:/unsafe', 'release/a\\b'])
def test_unsafe_zip_paths(tmp_path: Path, path: str) -> None:
    archive = tmp_path / 'release.zip'
    make_zip(archive, json.dumps(inventory()), extra=path)
    with pytest.raises(ValueError, match='release path'):
        verify_zip(archive)


def test_ambiguous_manifest_and_linked_zip_member(tmp_path: Path) -> None:
    archive = tmp_path / 'release.zip'
    manifest = json.dumps(inventory())
    make_zip(archive, manifest.replace('"file_count": 1', '"file_count": 1, "file_count": 1'))
    with pytest.raises(ValueError, match='duplicate'):
        verify_zip(archive)
    make_zip(archive, manifest)
    with zipfile.ZipFile(archive, 'a') as handle:
        info = zipfile.ZipInfo('release/link')
        info.create_system = 3
        info.external_attr = 0o120777 << 16
        handle.writestr(info, 'payload.txt')
    with pytest.raises(ValueError, match='nonregular'):
        verify_zip(archive)


def test_tracked_inventory_rejects_unlisted_committable_files(tmp_path: Path) -> None:
    (tmp_path / 'FILE_MANIFEST.json').write_text(json.dumps(inventory()), encoding='utf-8')
    (tmp_path / 'payload.txt').write_bytes(b'good')
    subprocess.run(['git', 'init', '-q'], cwd=tmp_path, check=True)
    subprocess.run(['git', 'add', 'FILE_MANIFEST.json', 'payload.txt'], cwd=tmp_path, check=True)
    assert verify_tree(tmp_path, tracked=True) == 1
    (tmp_path / 'extra.txt').write_bytes(b'not tracked yet')
    assert verify_tree(tmp_path, tracked=True) == 1
    subprocess.run(['git', 'add', 'extra.txt'], cwd=tmp_path, check=True)
    with pytest.raises(ValueError, match='inventory'):
        verify_tree(tmp_path, tracked=True)


def test_saved_numeric_evidence_replay_and_tampering() -> None:
    root = Path(__file__).resolve().parents[2]
    report = json.loads((root / 'validation/wave20/session1-design-campaign.json').read_text(encoding='utf-8'))
    summary = verify(report)
    assert summary['zero_heldout_correct'] == 813
    assert summary['control_design_correct'] == 144
    changed = deepcopy(report)
    changed['results'][0]['heldout']['references'][0][1] += 1
    with pytest.raises(ValueError, match='held-out reference'):
        verify(changed)
    changed = deepcopy(report)
    changed['results'][0]['proposal']['selected'] = [999, 999]
    with pytest.raises(ValueError, match='design or regime-change'):
        verify(changed)
    changed = deepcopy(report)
    changed['summary']['control_heldout_correct'] = 0
    with pytest.raises(ValueError, match='summary'):
        verify(changed)

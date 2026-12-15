from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from ix_blackfox.engineering import container_worker
from ix_blackfox.engineering.bounded_process import WorkerProcessError, capture


def test_worker_pipe_round_trip_at_exact_limit() -> None:
    data = b'x' * 131072
    assert capture([sys.executable, '-c', 'import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())'],
                   data, timeout=5, output_limit=len(data)) == data


@pytest.mark.parametrize('stream', ['stdout', 'stderr'])
def test_worker_pipe_overflow_fails_closed(stream: str) -> None:
    with pytest.raises(WorkerProcessError, match='output bounds'):
        capture([sys.executable, '-c', f'import sys;sys.{stream}.buffer.write(b"x"*65537)'],
                b'', timeout=5, output_limit=65536, error_limit=65536)


def test_worker_timeout_and_nonzero_exit() -> None:
    with pytest.raises(WorkerProcessError, match='timed out'):
        capture([sys.executable, '-c', 'import time;time.sleep(10)'], b'', timeout=1, output_limit=1024)
    with pytest.raises(WorkerProcessError, match='rejected'):
        capture([sys.executable, '-c', 'raise SystemExit(1)'], b'', timeout=5, output_limit=1024)


def test_container_overflow_requests_cleanup_without_fallback(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    exe = tmp_path / 'docker'
    monkeypatch.setattr(container_worker.shutil, 'which', lambda _: str(exe))
    captured: list[list[str]] = []

    def fail(args: list[str], *_: Any, **__: Any) -> bytes:
        captured.append(args)
        raise WorkerProcessError('output bounds')

    def cleanup(args: list[str], **_: Any) -> subprocess.CompletedProcess[bytes]:
        captured.append(args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(container_worker, 'capture', fail)
    monkeypatch.setattr(container_worker.subprocess, 'run', cleanup)
    with pytest.raises(RuntimeError, match='cleanup requested; no local fallback'):
        container_worker.run_container_experiment({'jobs': [], 'raw_only': False}, 'sha256:' + 'a'*64)
    assert len(captured) == 2
    assert captured[1] == [str(exe.resolve()), 'rm', '-f', captured[0][captured[0].index('--name') + 1]]

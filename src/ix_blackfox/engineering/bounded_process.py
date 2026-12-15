"""Portable bounded parent-side pipe capture for fixed worker executables.

This limits bytes retained by the parent and kills the direct child on failure.
It is not a process-tree sandbox. The container backend additionally requests
container cleanup; the operator controls and monitors the daemon.
"""
from __future__ import annotations

import subprocess
import threading
from pathlib import Path
from time import monotonic
from typing import BinaryIO


class WorkerProcessError(ValueError):
    """A worker failed; no partial output is eligible for verification."""


def capture(args: list[str], data: bytes, *, timeout: int, output_limit: int,
            error_limit: int = 256 * 1024, cwd: str | Path | None = None,
            env: dict[str, str] | None = None) -> bytes:
    """Drain both pipes concurrently, enforcing separate byte and wall limits."""
    if timeout <= 0 or output_limit <= 0 or error_limit <= 0:
        raise ValueError('invalid process bounds')
    process = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, bufsize=0, cwd=cwd, env=env)
    assert process.stdin is not None and process.stdout is not None and process.stderr is not None
    failed = threading.Event()
    output = bytearray()

    def drain(stream: BinaryIO, limit: int, destination: bytearray | None) -> None:
        count = 0
        try:
            with stream:
                while True:
                    chunk = stream.read(min(65536, limit - count + 1))
                    if not chunk:
                        return
                    count += len(chunk)
                    if count > limit:
                        failed.set()
                        return
                    if destination is not None:
                        destination.extend(chunk)
        except OSError:
            failed.set()

    def send(stream: BinaryIO) -> None:
        try:
            with stream:
                remaining = memoryview(data)
                while remaining:
                    written = stream.write(remaining)
                    if written is None or written <= 0:
                        failed.set()
                        return
                    remaining = remaining[written:]
        except OSError:
            failed.set()

    threads = [threading.Thread(target=drain, args=(process.stdout, output_limit, output), daemon=True),
               threading.Thread(target=drain, args=(process.stderr, error_limit, None), daemon=True),
               threading.Thread(target=send, args=(process.stdin,), daemon=True)]
    deadline = monotonic() + timeout
    for thread in threads:
        thread.start()
    try:
        while process.poll() is None or any(thread.is_alive() for thread in threads):
            if failed.is_set():
                raise WorkerProcessError('worker pipe failed or exceeded output bounds')
            remaining_time = deadline - monotonic()
            if remaining_time <= 0:
                raise WorkerProcessError('worker timed out')
            failed.wait(min(remaining_time, 0.02))
        if failed.is_set() or process.returncode != 0:
            raise WorkerProcessError('worker rejected request or exceeded output bounds')
        return bytes(output)
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        # Raw unbuffered pipes close on thread completion. A malicious local
        # process tree could retain a pipe: never accept partial results, and
        # do not wait indefinitely for descendant processes outside our control.
        for thread in threads:
            thread.join(timeout=0.2)

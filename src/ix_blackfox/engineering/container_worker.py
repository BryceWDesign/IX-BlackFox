"""Optional isolated learner in an operator-built immutable local Docker image.

Never fall back to the ordinary subprocess if this backend is selected. Docker
and image provenance are trusted deployment dependencies, not learner grants.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

from ix_blackfox.authority_crypto.encoding import canonical_bytes, strict_json
from ix_blackfox.engineering.bounded_process import capture
from ix_blackfox.engineering.worker import MAX_REQUEST, MAX_RESPONSE


def command(image: str, name: str) -> list[str]:
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', image) or not re.fullmatch(r'blackfox-cognition-[0-9a-f]{32}', name):
        raise ValueError('immutable local image ID and generated container name required')
    return ['run', '--rm', '--name', name, '--pull=never', '--interactive', '--network=none',
            '--read-only', '--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=16m', '--cap-drop=ALL',
            '--security-opt=no-new-privileges', '--pids-limit=32', '--memory=512m', '--memory-swap=512m',
            '--cpus=1', '--user=65534:65534', '--ipc=none', '--log-driver=none', image]


def run_container_experiment(request: dict[str, Any], image: str, *, timeout: int = 30) -> dict[str, Any]:
    data = canonical_bytes(request)
    if len(data) > MAX_REQUEST or type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError('container worker resource bounds')
    name = f'blackfox-cognition-{uuid.uuid4().hex}'
    args = command(image, name)
    executable = shutil.which('docker')
    if executable is None:
        raise RuntimeError('Docker backend unavailable; no local fallback')
    docker = str(Path(executable).resolve())
    # Daemon and Docker client configuration are operator-managed. No host
    # environment, sockets or mounts are forwarded to the learner container.
    try:
        response = capture([docker, *args], data, timeout=timeout, output_limit=MAX_RESPONSE)
        return strict_json(response)
    except (ValueError, OSError) as exc:
        # Killing the client does not necessarily stop its container. Request
        # removal for any failed run, including oversized or malformed output.
        try:
            subprocess.run([docker, 'rm', '-f', name], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired) as cleanup_error:
            raise RuntimeError('container worker failed; cleanup could not be confirmed; no local fallback') from cleanup_error
        raise RuntimeError('container worker failed; cleanup requested; no local fallback') from exc

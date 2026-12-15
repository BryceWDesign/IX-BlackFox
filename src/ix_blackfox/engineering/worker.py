"""Bounded subprocess adapter for the Zero learner (not an OS sandbox)."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from ix_blackfox.authority_crypto.encoding import canonical_bytes, strict_json
from ix_blackfox.engineering.bounded_process import WorkerProcessError, capture

MAX_REQUEST = 2 * 1024 * 1024
MAX_RESPONSE = 32 * 1024 * 1024


def run_experiment(request: dict[str, Any], *, timeout: int = 30) -> dict[str, Any]:
    """Only fixed local worker code; no operator keys, inherited tokens or shell."""
    data = canonical_bytes(request)
    if len(data) > MAX_REQUEST or type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("worker resource bounds")
    # Known installed package root; the caller cannot select executable code.
    package_root = str(Path(__file__).resolve().parents[2])
    bootstrap = 'import sys;sys.path.insert(0,sys.argv[1]);from ix_blackfox.engineering.worker import main;main()'
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR') if k in os.environ}
    with tempfile.TemporaryDirectory(prefix='blackfox-cognition-') as tmp:
        env.update({'TMP': tmp, 'TEMP': tmp, 'HOME': tmp, 'USERPROFILE': tmp})
        try:
            response = capture([sys.executable, '-I', '-c', bootstrap, package_root], data,
                               cwd=tmp, env=env, timeout=timeout, output_limit=MAX_RESPONSE)
        except WorkerProcessError as exc:
            raise ValueError('cognitive worker rejected request or exceeded output bounds') from exc
        return strict_json(response)


def _linux_limits() -> None:
    # Installed within the child, not via preexec_fn in a multithreaded host.
    # These are resource ceilings, not filesystem or network isolation.
    if sys.platform.startswith('linux'):
        import resource

        for kind, maximum in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, MAX_RESPONSE),
                              (resource.RLIMIT_AS, 1024 * 1024 * 1024), (resource.RLIMIT_CPU, 90),
                              (resource.RLIMIT_NOFILE, 64)):
            _, hard = resource.getrlimit(kind)
            limit = maximum if hard == resource.RLIM_INFINITY else min(hard, maximum)
            resource.setrlimit(kind, (limit, limit))


def main() -> None:
    _linux_limits()
    from ix_blackfox.engineering.cognition import CognitiveLab
    from ix_blackfox.engineering.contracts import Observation

    raw = sys.stdin.buffer.read(MAX_REQUEST + 1)
    if len(raw) > MAX_REQUEST:
        raise ValueError('worker request exceeds byte limit')
    request = strict_json(raw)
    if set(request) != {'jobs', 'raw_only'} or type(request['raw_only']) is not bool or not isinstance(request['jobs'], list) or not 1 <= len(request['jobs']) <= 12:
        raise ValueError("invalid worker request")
    lab = CognitiveLab(raw_only=request['raw_only'])
    def rows(value: Any) -> list[Observation]:
        if not isinstance(value, list) or not 1 <= len(value) <= 512:
            raise ValueError("invalid cohort")
        result = []
        for row in value:
            if set(row) != {'episode', 'ports', 'reference'}:
                raise ValueError("invalid observation shape")
            result.append(Observation(row['episode'], tuple(row['ports']), row['reference']))
        return result
    for job in request['jobs']:
        if set(job) != {'name', 'source', 'calibration'}:
            raise ValueError("invalid job shape")
        lab.acquire(job['name'], rows(job['source']), rows(job['calibration']))
    response = canonical_bytes(lab.candidate())
    if len(response) > MAX_RESPONSE:
        raise ValueError('worker response exceeds byte limit')
    sys.stdout.buffer.write(response)


if __name__ == '__main__':
    main()

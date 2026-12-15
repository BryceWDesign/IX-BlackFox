from __future__ import annotations

import pytest

from ix_blackfox.engineering import container_worker


def test_container_command_no_mounts_network_or_fallback(monkeypatch):
    image = 'sha256:' + 'a' * 64
    args = container_worker.command(image, 'blackfox-cognition-' + 'b' * 32)
    assert {'--network=none', '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges', '--user=65534:65534', '--pull=never'} <= set(args)
    assert not any(a in args for a in ('--privileged', '-v', '--mount', '--env', '--device'))
    with pytest.raises(ValueError):
        container_worker.command('mutable:tag', 'blackfox-cognition-' + 'b' * 32)
    monkeypatch.setattr(container_worker.shutil, 'which', lambda _: None)
    with pytest.raises(RuntimeError, match='no local fallback'):
        container_worker.run_container_experiment({'jobs': [], 'raw_only': False}, image)

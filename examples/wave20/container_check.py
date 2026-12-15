"""Smoke-test the actual isolated container; never falls back to local execution."""
from __future__ import annotations

import argparse
from itertools import product

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ix_blackfox.engineering.container_worker import run_container_experiment
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.verification import accept, assess


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('image')
    args = parser.parse_args()
    def rows(prefix: str) -> list[dict[str, object]]:
        return [{'episode': f'{prefix}-{i}', 'ports': list(x), 'reference': x[0] ^ x[1]}
                for i, x in enumerate(product((0, 1), repeat=3))]
    candidate = run_container_experiment({'jobs': [{'name': 'sensor', 'source': rows('src'), 'calibration': rows('cal')}],
                                          'raw_only': False}, args.image)
    references = [Observation(f'verifier-{i}', x, x[0] ^ x[1]) for i, x in enumerate(product((0, 1), repeat=3))]
    key = Ed25519PrivateKey.generate()
    report = assess(candidate, {'sensor': references}, key)
    if not accept(candidate, report, key.public_key()):
        raise RuntimeError('isolated candidate did not pass independent replay')
    print('Container worker and eight exhaustive static checks passed.')


if __name__ == '__main__':
    main()

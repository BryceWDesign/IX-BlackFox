"""Verify local demo proof, with demo keys explicitly not external trust roots."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ix_blackfox.authority_crypto.encoding import canonical_bytes, digest, strict_json
from ix_blackfox.engineering.verification import accept, evaluate


def verify(proof: dict[str, Any]) -> None:
    verifier = Ed25519PublicKey.from_public_bytes(bytes.fromhex(proof['verifier_public_key']))
    operator = Ed25519PublicKey.from_public_bytes(bytes.fromhex(proof['operator_public_key']))
    if verifier.public_bytes_raw() == operator.public_bytes_raw():
        raise ValueError('identical demo keys')
    candidate, assessment = proof['candidate'], proof['assessment']
    if not accept(candidate, assessment, verifier):
        raise ValueError('invalid assessment signature or binding')
    payload = candidate['payload']
    for name, rows in assessment['body']['checks'].items():
        for row in rows:
            value = evaluate(payload['bank'], payload['aliases'][name], tuple(row['ports']))
            if value != row['reference'] or value != row['value']:
                raise ValueError('assessment replay mismatch')
    for epoch, action, field in [(0, 'admit', 'approval'), (1, 'quarantine', 'quarantine')]:
        record = proof[field]
        body = record['body']
        operator.verify(bytes.fromhex(record['signature']), canonical_bytes(body))
        if (body['epoch'], body['action'], body['candidate'], body['assessment'], body['authorization']) != (epoch, action, candidate['digest'], digest(assessment['body']), False):
            raise ValueError('operator decision binding mismatch')
    for row in proof['advisories']:
        if row['candidate'] != candidate['digest'] or row['assessment'] != digest(assessment['body']) or row['authorization'] is not False:
            raise ValueError('advisory binding mismatch')
        if row['value'] != evaluate(payload['bank'], payload['aliases'][row['capability']], tuple(row['ports'])):
            raise ValueError('advisory replay mismatch')
    # The numerical result is not covered by the capability assessment signature.
    # Re-running the study is needed to check that separate simulation.


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('proof', type=Path)
    args = parser.parse_args()
    verify(strict_json(args.proof.read_bytes()))
    print('Verified demo signatures, exact snapshot bindings and reference/advisory replay. No external trust claim.')


if __name__ == '__main__':
    main()

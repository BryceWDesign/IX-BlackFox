"""Local operator-admission demonstration using a saved hybrid candidate.

Ephemeral operator key and temporary registry; no external dispatch occurs.
"""
from __future__ import annotations

import argparse
import gzip
import json
import tempfile
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from ix_blackfox.authority_crypto.encoding import (
    MAX_DOCUMENT_BYTES,
    digest,
    strict_json,
)
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.registry import AdvisoryRegistry, operator_decision


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    with gzip.open(args.report, 'rb') as stream:
        run = strict_json(stream.read(MAX_DOCUMENT_BYTES + 1))['runs'][0]
    candidate = run['candidate']
    recovery = run['recovery']
    payload = deepcopy(candidate['payload'])
    tool = recovery['tool']
    name = recovery['event']['record']['name']
    payload['bank'][tool['identity']] = tool
    payload['aliases'][name] = tool['identity']
    payload['events'].append(recovery['event'])
    hybrid = {'payload': payload, 'digest': digest(payload)}
    if hybrid['digest'] != recovery['candidate_digest']:
        raise ValueError('hybrid candidate mismatch')
    verifier = Ed25519PublicKey.from_public_bytes(bytes.fromhex(run['verifier_public_key']))
    operator = Ed25519PrivateKey.generate()
    expires = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    scope = 'wave20-recovery-demo'
    assessment = recovery['assessment']
    kwargs = {'scope': scope, 'candidate': hybrid['digest'], 'assessment': digest(assessment['body']),
              'expires_at': expires}
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'admission.db'
        registry = AdvisoryRegistry(path, scope, verifier, operator.public_key())
        decision = operator_decision(operator, epoch=0, action='admit', **kwargs)
        try:
            registry.admit(hybrid, run['assessment'], decision)
        except ValueError:
            old_rejected = True
        else:
            raise ValueError('prior assessment was incorrectly accepted')
        admitted = registry.admit(hybrid, assessment, decision)
        registry = AdvisoryRegistry(path, scope, verifier, operator.public_key())
        check = assessment['body']['checks'][name][0]
        # Operational observation is unlabeled; reference compared by test host only.
        observation = Observation('recovery-demo-unlabeled', tuple(check['ports']))
        advisory = registry.advisory(name, observation)
        if advisory['value'] != check['reference'] or advisory['authorization'] is not False:
            raise ValueError('invalid advisory')
        quarantined = registry.quarantine(operator_decision(operator, epoch=admitted,
                                                             action='quarantine', **kwargs))
        registry = AdvisoryRegistry(path, scope, verifier, operator.public_key())
        try:
            registry.advisory(name, observation)
        except ValueError:
            quarantine_rejected = True
        else:
            raise ValueError('quarantined advisory remained usable')
        print(json.dumps({'old_assessment_rejected': old_rejected, 'admission_epoch': admitted,
                          'advisory_correct': True, 'authorization': False,
                          'quarantine_epoch': quarantined, 'quarantine_survived_restart': quarantine_rejected},
                         indent=2, sort_keys=True))


if __name__ == '__main__':
    main()

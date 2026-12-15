"""Replay saved signed candidate assessments without private keys or learning."""
from __future__ import annotations

import argparse
import gzip
import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ix_blackfox.authority_crypto.encoding import (
    MAX_DOCUMENT_BYTES,
    canonical_bytes,
    digest,
    strict_json,
)
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.verification import accept, assessment_body


def verify(report: dict[str, Any]) -> dict[str, int]:
    if report['schema'] != 'wave20.development-campaign.v1' or report['authorization'] is not False:
        raise ValueError('invalid campaign envelope')
    if not 1 <= len(report['runs']) <= 2 or report['summary'] != [r['summary'] for r in report['runs']]:
        raise ValueError('invalid campaign inventory')
    counts = {'trials': 0, 'zero_assessment_checks': 0, 'hybrid_assessment_checks': 0,
              'shifted_assessments_rejected': 0}
    for run in report['runs']:
        candidate, signed = run['candidate'], run['assessment']
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(run['verifier_public_key']))
        if not accept(candidate, signed, key):
            raise ValueError('Zero assessment rejected')
        counts['zero_assessment_checks'] += sum(len(rows) for rows in signed['body']['checks'].values())
        recovery = run['recovery']
        event, tool = recovery['event'], recovery['tool']
        if (event['kind'] != 'conventional_recovery' or event['record'] != recovery['report']
                or event['record']['method'] != 'conventional_exact_raw_tree'
                or event['record']['source_candidate'] != candidate['digest']
                or event['record']['authorization'] is not False
                or event['record']['exhaustive_probe_bound'] is not True):
            raise ValueError('invalid recovery provenance')
        new = deepcopy(candidate['payload'])
        name = event['record']['name']
        if name in new['aliases'] or tool['identity'] in new['bank']:
            raise ValueError('recovery replaces existing capability')
        new['aliases'][name] = tool['identity']
        new['bank'][tool['identity']] = tool
        new['events'].append(event)
        hybrid = {'payload': new, 'digest': digest(new)}
        if hybrid['digest'] != recovery['candidate_digest'] or not accept(hybrid, recovery['assessment'], key):
            raise ValueError('hybrid assessment rejected')
        counts['hybrid_assessment_checks'] += sum(len(rows) for rows in recovery['assessment']['body']['checks'].values())
        shifted = run['changed_assessment']
        key.verify(bytes.fromhex(shifted['signature']), canonical_bytes(shifted['body']))
        cohorts = {n: [Observation(r['episode'], tuple(r['ports']), r['reference']) for r in rows]
                   for n, rows in shifted['body']['checks'].items()}
        if (assessment_body(candidate, cohorts) != shifted['body'] or shifted['body']['passed'] is not False
                or accept(candidate, shifted, key)):
            raise ValueError('shifted negative control not rejected')
        counts['shifted_assessments_rejected'] += 1
        counts['trials'] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    with gzip.open(args.report, 'rb') as stream:
        report = strict_json(stream.read(MAX_DOCUMENT_BYTES + 1))
    print(json.dumps(verify(report), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()

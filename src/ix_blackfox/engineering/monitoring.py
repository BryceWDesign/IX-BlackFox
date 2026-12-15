"""Independent reference contradictions, not learner-supplied authority.

Only a separately provisioned verifier can attest a reference. A finding is
bound to the current registry epoch and the exact admitted candidate. A
trusted host must deliver the finding; this is not a sensor authenticity proof.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from ix_blackfox.authority_crypto.encoding import canonical_bytes
from ix_blackfox.autonomy.contracts import identifier, timestamp
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.verification import evaluate


def contradiction_body(candidate: dict[str, Any], *, scope: str, epoch: int,
                       capability: str, row: Observation, expires_at: str) -> dict[str, Any]:
    if row.reference is None or type(epoch) is not int or epoch < 1:
        raise ValueError('monitor requires a reference and an active epoch')
    payload = candidate['payload']
    tool = payload['aliases'][capability]
    value = evaluate(payload['bank'], tool, row.ports)
    if value == row.reference:
        raise ValueError('monitor does not establish a contradiction')
    return {'schema': 'wave20.contradiction.v1', 'scope': identifier(scope),
            'epoch': epoch, 'candidate': candidate['digest'], 'capability': capability,
            'tool': tool, 'episode': row.episode, 'ports': list(row.ports),
            'reference': row.reference, 'value': value, 'expires_at': expires_at,
            'authorization': False}


def sign_contradiction(candidate: dict[str, Any], *, scope: str, epoch: int,
                       capability: str, row: Observation, verifier: Ed25519PrivateKey,
                       expires_at: str) -> dict[str, Any]:
    """Verifier-side helper. Reference acquisition remains externally governed."""
    body = contradiction_body(candidate, scope=scope, epoch=epoch, capability=capability,
                              row=row, expires_at=expires_at)
    return {'body': body, 'signature': verifier.sign(canonical_bytes(body)).hex()}


def validate_contradiction(candidate: dict[str, Any], assessment: dict[str, Any],
                           finding: dict[str, Any], *, scope: str, epoch: int,
                           verifier: Ed25519PublicKey) -> str:
    """Replay signed finding, including scope, expiry, value and fresh episode."""
    try:
        if set(finding) != {'body', 'signature'}:
            raise ValueError('invalid monitor envelope')
        body = finding['body']
        verifier.verify(bytes.fromhex(finding['signature']), canonical_bytes(body))
        now = datetime.now(UTC)
        if not now < timestamp(body['expires_at']) <= now + timedelta(minutes=5):
            raise ValueError('monitor finding expired or outside window')
        row = Observation(body['episode'], tuple(body['ports']), body['reference'])
        expected = contradiction_body(candidate, scope=scope, epoch=epoch,
                                      capability=body['capability'], row=row,
                                      expires_at=body['expires_at'])
        if canonical_bytes(body) != canonical_bytes(expected):
            raise ValueError('monitor finding binding mismatch')
        if contains_episode(candidate['payload']['events'], row.episode) or contains_episode(assessment['body']['checks'], row.episode):
            raise ValueError('monitor episode replay')
        return row.episode
    except (InvalidSignature, KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError('invalid monitor finding') from exc


def contains_episode(value: Any, episode: str) -> bool:
    # Iterative traversal avoids recursion through learner-controlled history.
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            if item.get('episode') == episode:
                return True
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return False


def provenance_tokens(candidate: dict[str, Any]) -> set[str]:
    """Conservative whole-snapshot invalidation, including non-call lineage.

    This tracks known content, not semantic equivalence or source authenticity.
    A fresh independently assessed acquisition must have distinct lineage.
    """
    payload = candidate['payload']
    tokens = {'candidate:' + candidate['digest']}
    for key, tool in payload['bank'].items():
        tokens.add('tool:' + key)
        tokens.add('source:' + tool['source'])
    for event in payload['events']:
        tokens.add('event:' + event['digest'])
        if event['kind'] == 'conventional_recovery':
            tokens.add('candidate:' + event['record']['source_candidate'])
    return tokens

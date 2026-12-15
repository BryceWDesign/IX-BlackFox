"""Consume a verified capability only as a read-only engineering advisory."""
from __future__ import annotations

from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.autonomy.contracts import parse_plan
from ix_blackfox.engineering.contracts import Observation, detached
from ix_blackfox.engineering.verification import accept, evaluate
from ix_blackfox.verification.contracts import parse_contract


def recommend(candidate: dict[str, Any], assessment: dict[str, Any], verifier: Ed25519PublicKey,
              capability: str, observation: Observation) -> dict[str, Any]:
    if observation.reference is not None:
        raise ValueError("target reference must not be supplied")
    if not accept(candidate, assessment, verifier):
        raise ValueError("candidate lacks verified assessment")
    payload = candidate['payload']
    if capability not in payload['aliases']:
        raise ValueError("capability not admitted in this snapshot")
    value = evaluate(payload['bank'], payload['aliases'][capability], observation.ports)
    return {'schema': 'wave20.advisory.v1', 'candidate': candidate['digest'],
            'assessment': digest(assessment['body']), 'capability': capability,
            'episode': observation.episode, 'ports': list(observation.ports), 'value': value,
            'status': 'withheld' if value is None else 'conditional_proposal', 'authorization': False}


def review_plan(advisory: dict[str, Any], proposed_plan: dict[str, Any]) -> dict[str, Any]:
    """Translate a host-supplied investigation into the existing plan contract.

    The returned normalized plan is NOT registered or approved; submit using
    the existing Wave 18/19 gateway, where authorization remains unchanged.
    """
    if advisory.get('schema') != 'wave20.advisory.v1' or advisory.get('authorization') is not False or advisory.get('status') != 'conditional_proposal' or type(advisory.get('value')) is not int or advisory['value'] not in (0, 1):
        raise ValueError("advisory not eligible for review")
    return {'schema': 'wave20.review_packet.v1', 'advisory_digest': digest(advisory),
            'plan': parse_plan(proposed_plan), 'authorization': False}


def verification_proposal(advisory: dict[str, Any], plan: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    """Create an exact Wave 19 proposal; caller must separately authenticate.

    The contract artifact hash binds the advisory to the proposed change.
    No submission, approval, or dispatch occurs here.
    """
    packet = review_plan(advisory, plan)
    checked = parse_contract(contract, packet['plan'])
    if checked['change']['artifact_sha256'] != packet['advisory_digest']:
        raise ValueError("verification contract must bind the advisory")
    proposal: dict[str, Any] = detached({'plan': plan, 'contract': contract})
    return proposal

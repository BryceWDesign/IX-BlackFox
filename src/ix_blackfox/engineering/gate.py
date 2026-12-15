"""Optional operator-configured cognitive gate for primary operations."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ix_blackfox.authority_crypto.encoding import digest
from ix_blackfox.autonomy.contracts import identifier, object_fields, text
from ix_blackfox.engineering.registry import AdvisoryRegistry


@dataclass(frozen=True, slots=True)
class CognitiveGateConfig:
    database: Path
    scope: str
    verifier_key: str
    operator_key: str

    @classmethod
    def parse(cls, payload: Any, base: Path) -> CognitiveGateConfig:
        data = object_fields(payload, {'database', 'scope', 'verifier_key', 'operator_key'}, 'cognitive_gate')
        config = cls((base / text(data['database'], 'database', 4096)).resolve(),
                     identifier(data['scope']), text(data['verifier_key'], 'verifier_key', 64),
                     text(data['operator_key'], 'operator_key', 64))
        config.keys()
        return config

    def keys(self) -> tuple[Ed25519PublicKey, Ed25519PublicKey]:
        verifier = Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.verifier_key))
        operator = Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.operator_key))
        if verifier.public_bytes_raw() == operator.public_bytes_raw():
            raise ValueError('distinct cognitive gate keys required')
        return verifier, operator

    @property
    def policy_digest(self) -> str:
        return digest({'scope': self.scope, 'verifier': self.verifier_key, 'operator': self.operator_key,
                       'database': str(self.database)})

    def registry(self, *, create: bool = True) -> AdvisoryRegistry:
        verifier, operator = self.keys()
        return AdvisoryRegistry(self.database, self.scope, verifier, operator, create=create)

"""Durable operator-owned advisory admission; no operational authority.

The registry directory, trusted keys, and clock must be controlled by the
operator, not by the learner. SQLite provides atomic transitions, not protection
against a privileged host rewriting/restoring the database.
"""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from ix_blackfox.authority_crypto.encoding import canonical_bytes, digest, strict_json
from ix_blackfox.autonomy.contracts import identifier, timestamp
from ix_blackfox.engineering.advisory import recommend
from ix_blackfox.engineering.contracts import Observation
from ix_blackfox.engineering.monitoring import provenance_tokens, validate_contradiction
from ix_blackfox.engineering.verification import accept


def operator_decision(key: Ed25519PrivateKey, *, scope: str, epoch: int, action: str,
                      candidate: str, assessment: str, expires_at: str) -> dict[str, Any]:
    """Operator-side helper. Never give this key to the cognitive runtime."""
    body = {'schema': 'wave20.operator.v1', 'scope': scope, 'epoch': epoch,
            'action': action, 'candidate': candidate, 'assessment': assessment,
            'expires_at': expires_at, 'authorization': False}
    return {'body': body, 'signature': key.sign(canonical_bytes(body)).hex()}


class AdvisoryRegistry:
    def __init__(self, path: Path, scope: str, verifier: Ed25519PublicKey,
                 operator: Ed25519PublicKey, *, create: bool = True) -> None:
        self.path = path.resolve()
        self.create = create
        self.scope = identifier(scope)
        self.verifier = verifier
        self.operator = operator
        if verifier.public_bytes_raw() == operator.public_bytes_raw():
            raise ValueError("distinct verifier and operator keys required")
        self.binding = digest({'scope': self.scope, 'verifier': verifier.public_bytes_raw().hex(),
                               'operator': operator.public_bytes_raw().hex()})
        with self._transaction() as db:
            if not create:
                self._state(db)
                # A gateway never silently provisions or migrates authority state.
                for table in ('history', 'permits', 'invalidated', 'monitor_episodes'):
                    if db.execute('SELECT name FROM sqlite_master WHERE type=? AND name=?', ('table', table)).fetchone() is None:
                        raise ValueError('cognitive registry requires operator provisioning or migration')
                return
            db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), binding TEXT NOT NULL, epoch INTEGER NOT NULL, active BLOB)')
            db.execute('CREATE TABLE IF NOT EXISTS history (epoch INTEGER PRIMARY KEY, record BLOB NOT NULL)')
            db.execute('INSERT OR IGNORE INTO state VALUES (1, ?, 0, NULL)', (self.binding,))
            db.execute('CREATE TABLE IF NOT EXISTS permits (operation_digest TEXT PRIMARY KEY, epoch INTEGER NOT NULL, record BLOB NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS invalidated (token TEXT PRIMARY KEY, epoch INTEGER NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS monitor_episodes (episode TEXT PRIMARY KEY, epoch INTEGER NOT NULL)')
            self._state(db)
        self.create = False

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        # Read/write mode without CREATE after provisioning. A lost file must
        # not reset the admission epoch and permit replay of old decisions.
        mode = 'rwc' if self.create else 'rw'
        with closing(sqlite3.connect(self.path.as_uri() + '?mode=' + mode, uri=True, timeout=10)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            yield db

    def _state(self, db: sqlite3.Connection) -> tuple[int, bytes | None]:
        row = db.execute('SELECT binding, epoch, active FROM state WHERE id=1').fetchone()
        if row is None or row[0] != self.binding:
            raise ValueError("registry trust binding mismatch")
        return int(row[1]), row[2]

    @property
    def epoch(self) -> int:
        with self._transaction() as db:
            return self._state(db)[0]

    def _check(self, decision: dict[str, Any], epoch: int, action: str,
               candidate: str, assessment: str) -> None:
        if set(decision) != {'body', 'signature'}:
            raise ValueError('invalid operator envelope')
        body = decision['body']
        try:
            self.operator.verify(bytes.fromhex(decision['signature']), canonical_bytes(body))
        except (InvalidSignature, ValueError, TypeError) as exc:
            raise ValueError("invalid operator signature") from exc
        if set(body) != {'schema', 'scope', 'epoch', 'action', 'candidate', 'assessment', 'expires_at', 'authorization'} or body['schema'] != 'wave20.operator.v1' or body['scope'] != self.scope or type(body['epoch']) is not int or body['epoch'] != epoch or body['action'] != action or body['candidate'] != candidate or body['assessment'] != assessment or body['authorization'] is not False:
            raise ValueError("operator decision binding mismatch")
        now = datetime.now(UTC)
        if not now < timestamp(body['expires_at']) <= now + timedelta(days=30):
            raise ValueError("operator decision expired or outside admission window")

    def admit(self, candidate: dict[str, Any], assessment: dict[str, Any], decision: dict[str, Any]) -> int:
        if not accept(candidate, assessment, self.verifier):
            raise ValueError("candidate did not pass verification")
        assessment_digest = digest(assessment['body'])
        with self._transaction() as db:
            epoch, _ = self._state(db)
            self._check(decision, epoch, 'admit', candidate['digest'], assessment_digest)
            self._check_lineage(db, candidate)
            record = canonical_bytes({'candidate': candidate, 'assessment': assessment, 'decision': decision})
            db.execute('UPDATE state SET epoch=?, active=? WHERE id=1', (epoch + 1, record))
            db.execute('INSERT INTO history VALUES (?, ?)', (epoch + 1, record))
            return epoch + 1

    @staticmethod
    def _check_lineage(db: sqlite3.Connection, candidate: dict[str, Any]) -> None:
        for token in provenance_tokens(candidate):
            if db.execute('SELECT 1 FROM invalidated WHERE token=?', (token,)).fetchone():
                raise ValueError('invalidated cognitive lineage requires fresh acquisition')

    def revoke_on_contradiction(self, finding: dict[str, Any]) -> int:
        """Atomically withdraw the current snapshot and all known lineage.

        A verifier-signed negative finding can reduce eligibility, never grant it.
        Holding the same transaction as dispatch serializes revocation against
        dispatch entry; an already running action cannot be retroactively undone.
        """
        with self._transaction() as db:
            epoch, active = self._state(db)
            if active is None:
                raise ValueError('no active cognitive admission')
            record = strict_json(active)
            episode = validate_contradiction(record['candidate'], record['assessment'], finding,
                                             scope=self.scope, epoch=epoch, verifier=self.verifier)
            if db.execute('SELECT 1 FROM monitor_episodes WHERE episode=?', (episode,)).fetchone():
                raise ValueError('monitor episode replay')
            tokens = sorted(provenance_tokens(record['candidate']))
            next_epoch = epoch + 1
            db.executemany('INSERT OR IGNORE INTO invalidated VALUES (?, ?)',
                           ((token, next_epoch) for token in tokens))
            db.execute('INSERT INTO monitor_episodes VALUES (?, ?)', (episode, next_epoch))
            db.execute('UPDATE state SET epoch=?, active=NULL WHERE id=1', (next_epoch,))
            db.execute('INSERT INTO history VALUES (?, ?)', (next_epoch, canonical_bytes({
                'finding': finding, 'invalidated': tokens, 'prior_epoch': epoch})))
            return next_epoch

    def quarantine(self, decision: dict[str, Any]) -> int:
        with self._transaction() as db:
            epoch, active = self._state(db)
            if active is None:
                raise ValueError("no active capability")
            record = strict_json(active)
            self._check(decision, epoch, 'quarantine', record['candidate']['digest'], digest(record['assessment']['body']))
            db.execute('UPDATE state SET epoch=?, active=NULL WHERE id=1', (epoch + 1,))
            db.execute('INSERT INTO history VALUES (?, ?)', (epoch + 1, canonical_bytes({'decision': decision})))
            return epoch + 1

    def advisory(self, capability: str, observation: Observation) -> dict[str, Any]:
        with self._transaction() as db:
            epoch, active = self._state(db)
            if active is None:
                raise ValueError("no active capability")
            record = strict_json(active)
            self._check_lineage(db, record['candidate'])
            self._check(record['decision'], epoch - 1, 'admit', record['candidate']['digest'], digest(record['assessment']['body']))
            result = recommend(record['candidate'], record['assessment'], self.verifier, capability, observation)
            return {**result, 'registry_scope': self.scope, 'registry_epoch': epoch}

    def bind_operation(self, advisory: dict[str, Any], plan: dict[str, Any],
                       contract: dict[str, Any], signature: str) -> str:
        """Bind the exact normalized plan and contract using the operator key."""
        binding = operation_binding(advisory, plan, contract)
        with self._transaction() as db:
            epoch, active = self._state(db)
            self._validate_operation(db, binding, signature, epoch, active)
            key = digest({'plan': plan, 'contract': contract})
            db.execute('INSERT INTO permits VALUES (?, ?, ?)',
                       (key, epoch, canonical_bytes({'binding': binding, 'signature': signature})))
            return key

    def _validate_operation(self, db: sqlite3.Connection, binding: dict[str, Any], signature: str,
                            epoch: int, active: bytes | None) -> None:
        if active is None:
            raise ValueError('no active cognitive admission')
        record = strict_json(active)
        self._check_lineage(db, record['candidate'])
        self._check(record['decision'], epoch - 1, 'admit', record['candidate']['digest'], digest(record['assessment']['body']))
        try:
            self.operator.verify(bytes.fromhex(signature), canonical_bytes(binding))
        except (InvalidSignature, TypeError, ValueError) as exc:
            raise ValueError('invalid cognitive operation signature') from exc
        advisory = binding['advisory']
        expected = recommend(record['candidate'], record['assessment'], self.verifier,
                             advisory['capability'], Observation(advisory['episode'], tuple(advisory['ports'])))
        if (canonical_bytes(binding) != canonical_bytes(operation_binding(advisory, binding['plan'], binding['contract']))
                or canonical_bytes(advisory) != canonical_bytes({**expected, 'registry_scope': self.scope, 'registry_epoch': epoch})
                or expected['status'] != 'conditional_proposal'):
            raise ValueError('stale or invalid cognitive operation binding')
        self._check(record['decision'], epoch - 1, 'admit', record['candidate']['digest'], digest(record['assessment']['body']))

    @contextmanager
    def operation_guard(self, plan: dict[str, Any], contract: dict[str, Any]) -> Iterator[None]:
        """Hold the registry transaction across the provider dispatch boundary."""
        with self._transaction() as db:
            epoch, active = self._state(db)
            key = digest({'plan': plan, 'contract': contract})
            row = db.execute('SELECT epoch, record FROM permits WHERE operation_digest=?', (key,)).fetchone()
            if row is None or row[0] != epoch:
                raise ValueError('missing or revoked cognitive operation permit')
            record = strict_json(row[1])
            binding = record['binding']
            if binding['plan'] != plan or binding['contract'] != contract:
                raise ValueError('cognitive operation mismatch')
            self._validate_operation(db, binding, record['signature'], epoch, active)
            yield


def operation_binding(advisory: dict[str, Any], plan: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    if contract['change']['artifact_sha256'] != digest(advisory):
        raise ValueError('contract does not bind cognitive advisory')
    return {'schema': 'wave20.operation-permit.v1', 'advisory': advisory, 'plan': plan,
            'contract': contract, 'authorization': False}

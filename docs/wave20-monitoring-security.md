# Wave 20 Session 3: cognitive monitoring and operational failure containment

## Threat model and boundaries

The cognitive worker is an untrusted source of proposals, not an authority. A separately controlled reference verifier can attest contradictory measurements; the operator alone can admit a candidate or sign a cognitive operation permit. Both remain distinct from the ordinary Wave 19 dispatch authorization and outcome observers. In this implementation a verifier can cause a denial of service by revoking cognition, but cannot grant execution authority. A trusted service must deliver monitor findings; a local Zero monitor result by itself is not authoritative. The reference source, clock, database directory, private key custody, executable/image provenance and Docker daemon remain trusted deployment dependencies. No independent attestation of physical measurements, privileged host compromise protection or external anti-rollback service is provided.

## Signed contradiction and conservative invalidation

For an already admitted candidate, the verifier obtains a fresh labeled static binary reference and independently evaluates the exact admitted capability. A contradiction (including a withheld value against a valid reference) may be signed:

```python
from datetime import UTC, datetime, timedelta
from ix_blackfox.engineering.monitoring import sign_contradiction
from ix_blackfox.engineering.contracts import Observation

# The verifier owns verifier_private_key; the learner does not possess it.
# The host supplies the exact active candidate, externally obtained reference,
# scope and epoch. These variables are supplied by the authorized deployment.
finding = sign_contradiction(
    active_candidate, scope=registry.scope, epoch=registry.epoch,
    capability=capability_name, row=Observation(episode_id, observed_ports, reference),
    verifier=verifier_private_key,
    expires_at=(datetime.now(UTC) + timedelta(minutes=2)).isoformat(),
)
registry.revoke_on_contradiction(finding)
```

The registry checks the distinct verifier key, signature, schema, scope, exact active candidate, epoch, capability identity, reference, independently replayed result, five-minute validity window and episode freshness against the active evidence and prior accepted monitor findings. Agreeing observations cannot revoke. The new epoch, removed active snapshot, signed finding and invalidated lineage tokens commit in one SQLite transaction. A fault before commit rolls all writes back. The caller must handle a failed delivery and retry a still-valid finding or suspend the affected deployment; a failed write is not evidence of a successful revocation.

For safety this implementation deliberately invalidates the **entire active snapshot**, including its conventional recovery tools and shared known event, tool, source and recovery-ancestor content identities, rather than assuming that absence of a runtime call edge proves independence. The registry rejects known invalidated lineage even after restart, even if the operator signs a new admission. Historical proof is retained. A new independently assessed acquisition with distinct known lineage and a separate operator decision can be admitted. This is conservative: it can also deny unaffected tools and otherwise valid repaired snapshots sharing old provenance. It does not prove semantic equivalence, authenticate observations, or detect arbitrary fabricated/relabelled source histories. The fresh-acquisition test deliberately demonstrates a new content identity even with equivalent behavior and new reference episodes; it does not reconcile the previously contradictory physical reference. The verifier and operator must investigate that conflict before admission in a real deployment. Automated cross-context conflict reconciliation and an independently authenticated evidence source remain open acceptance items. Those require independent provenance and trust-root infrastructure; a hash-linked learner history alone is not proof of original acquisition.

The existing explicit operator quarantine is distinct: it invalidates the current epoch but can permit the same snapshot to be independently readmitted. Signed contradiction revocation records persistent lineage denial. The operator cannot use the normal readmission path to clear these denials. No automatic restoration or reset is supplied. The learner never edits policy, signs permits or controls registry files. A trusted operator should provision an existing database explicitly using `CognitiveGateConfig.registry(create=True)` before starting a configured gateway, including migration from earlier candidate schemas. Gateway request handling uses `create=False` and SQLite read/write mode; missing or unprovisioned state blocks dispatch and is not silently re-created. An already provisioned registry object also opens without CREATE on subsequent operations. A full privileged replacement of the database with an older valid copy is outside this guarantee; preserve externally trusted backups/checkpoints and do not treat resetting a database as recovery.

The exact-plan permit and final dispatch guard use the same registry transaction boundary as revocation. After revocation commits, an old permit cannot enter dispatch. A provider call already inside the guard may finish before the revocation commits; there is no retroactive cancellation. SQLite lock timeout or a failed monitor delivery is a fault to handle, not a successful revocation. Wave 19's independently authorized follow-up/recovery path remains available even if the cognitive registry is unavailable or quarantined, subject to its existing requirements.

## Bounded worker I/O

Both the closed-data local worker and optional Docker client now use a common concurrent pipe-capture helper. It limits retained stdout to 32 MiB, stderr to 256 KiB, and enforces the configured wall deadline. Output overflow, pipe failure, timeout and nonzero exit reject the entire response; no partial candidate is accepted. The direct child is killed on failure. Linux's existing hard CPU/address-space/file/open-descriptor limits remain enabled. The Docker path requests named-container removal for every failed invocation, including malformed response, not only timeout. There is no automatic fallback to the ordinary worker. A cleanup request is not proof that the daemon removed the container; monitor daemon state. The local helper is not a malicious process-tree sandbox, and no actual Docker daemon or Windows runtime was available locally. Host configuration and image trust remain required.

## Reproduction

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q tests/engineering/test_monitoring.py tests/engineering/test_bounded_process.py tests/engineering/test_container_worker.py tests/autonomy/test_wave20_handoff.py
```

The tests exercise signed-negative admission withdrawal in a hybrid bank with a conventional tool that has no runtime call edge, re-admission denial, fresh acquisition, wrong signer, tampering, signed false value, stale epoch, wrong scope, expired/replayed reference, agreeing reference, missing database, atomic fault rollback, registry/dispatch serialization, exact-plan and real local gateway dispatch rejection, normal Wave 19 recovery, child pipe bounds and mocked Docker cleanup. They do not certify production isolation or external security. See the Session 3 logs and report in `validation/wave20/` and the overall development contract.

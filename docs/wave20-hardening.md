# Wave 20 continuation: executable boundaries and operator setup

Release version remains 0.8.0. The prior candidate is retained as a provenance baseline; this continuation is not a new version or a declaration of AGI.

## Cognitive admission and dispatch enforcement

The default Wave 19 control plane still runs without Zero. In a dedicated Wave 20 gateway deployment, add the following optional object inside the existing `autonomy` configuration (which must already have valid Wave 19 verification settings). The strings below describe required values, not working credentials:

```json
{
  "cognitive_gate": {
    "database": "state/cognitive-admission.sqlite3",
    "scope": "engineering-lab",
    "verifier_key": "<64 lowercase hex characters from a separately controlled Ed25519 public key>",
    "operator_key": "<64 lowercase hex characters from a distinct Ed25519 public key>"
  }
}
```

Provision the two public keys and the registry in the operator's service environment; keep private keys outside the learner, repository and container. The registry must be in a separate operator-owned directory, distinct from the gateway, mesh and receipt databases. An administrator must enforce filesystem permissions, service identities and backups. No protection against a privileged administrator replacing the database or rolling the clock back is claimed.

The operator first admits a separately assessed candidate (`AdvisoryRegistry.admit`). After inspecting an advisory and the exact proposed operation, the operator binds them together:

```python
from ix_blackfox.authority_crypto.encoding import canonical_bytes, digest
from ix_blackfox.autonomy.contracts import parse_plan
from ix_blackfox.engineering.advisory import verification_proposal
from ix_blackfox.engineering.registry import operation_binding
from ix_blackfox.verification.contracts import parse_contract

# registry, operator_private_key, advisory, raw_plan and raw_contract
# are supplied by the authorized operator; the learner has none of these keys.
raw_contract["change"]["artifact_sha256"] = digest(advisory)
plan = parse_plan(raw_plan)
contract = parse_contract(raw_contract, plan)
permit = operation_binding(advisory, plan, contract)
signature = operator_private_key.sign(canonical_bytes(permit)).hex()
registry.bind_operation(advisory, plan, contract, signature)
proposal = verification_proposal(advisory, raw_plan, raw_contract)
```

Submit the resulting proposal through the existing authenticated `/v1/operations/propose-verification` endpoint. The normal conditions, exact human approval, revision-bound signed evidence, provider scope, dispatch authorization and closure requirements remain in force. The cognitive permit is *additional*, not a replacement for any existing gate. The registry replays its signed assessment and the advisory, binds the exact normalized plan and contract, checks admission expiry and epoch, and holds its transaction during the final provider-dispatch guard. A committed quarantine or re-admission invalidates earlier permits; an already entered provider call cannot be retroactively canceled. A changed or removed cognitive policy cannot authorize an already bound primary operation. The configuration deliberately applies to all new primary managed operations in that deployment. Wave 19 rollback/remediation follows its own previously enforced failure and independent authorization rules so that cognition quarantine cannot disable recovery.

## Resource controls

The ordinary worker is a fixed closed-data subprocess: stripped environment, temporary working directory, bounded JSON, wall timeout; on Linux, hard ceilings for CPU time, address space, open files, file output and core dumps. It is not a malicious-code sandbox. Windows execution of this new version has not been performed locally. The reciprocal repair and M2 instrument methods are exposed through the in-process research adapter and independently verified as static programs; the subprocess protocol currently supports table-acquisition jobs only.

For optional container isolation, build the source image from a trusted base (for deployed use supply a verified digest):

```bash
docker build -f deployment/wave20/Dockerfile -t blackfox-cognitive-local .
image=$(docker image inspect --format '{{.Id}}' blackfox-cognitive-local)
python examples/wave20/container_check.py "$image"
```

`container_worker.run_container_experiment` accepts only an immutable local image ID, no mounts or forwarded credentials, no network, read-only root, non-root user, no capabilities, no new privileges and bounded CPU, memory and process count. Docker is operator-owned and must not be reachable by the learner. No automatic local fallback. The command and unavailable-backend paths were unit tested; a live Docker engine was not available here. The hosted Wave 20 workflow includes a real container smoke-test job. A successful smoke test would not establish resistance to container escape or production certification.

## Reproduce new research evidence

```console
python -m pip install -e ".[dev]"
python -m pytest -q tests/engineering tests/autonomy/test_wave20_handoff.py
python examples/wave20/run.py --output wave20-proof
python examples/wave20/verify.py wave20-proof/proof.json
python examples/wave20/campaign.py --output wave20-proof/campaign.json
python -m ruff check .
python -m mypy src
python -m pytest -q
```

The synthetic campaign compares a fixed-order probe policy against a conventional minimax-interval adaptive policy under equal cost. It uses separate numerical reference implementations of a thermal transient, resistor divider and static cantilever; all share idealized model assumptions with their corresponding predictions. A single acquired Zero detector is reused across all three domains without retraining; the conventional Boolean comparator is an equally successful control. This is predicate transfer across model outputs, not evidence of general cross-domain learning or invention of physics. The acquired instrument and reciprocal repair tests use authored static binary environments with independent-in-code exhaustive reference replay, not blind externally authored validation. Signed assessment verification now recomputes exact coverage and values, not merely a signature. A signature cannot establish the physical truth or independence of the supplied references.

## Session 3 extension

The gateway now opens an explicitly provisioned registry without CREATE; provision/migrate using `CognitiveGateConfig.registry(create=True)` in the trusted operator environment before serving requests. Signed contradiction revocation and bounded parent-side pipe capture are described in [monitoring security](wave20-monitoring-security.md). A lost registry must not be reset automatically.

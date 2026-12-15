# Wave 20 — High-Consequence Engineering Intelligence Fabric

## 0.8.0 release candidate, not a validated operational product

Wave 20 retains the Wave 19 gateway, authority, evidence and closure systems, and integrates an unchanged copy of the IX-Zero v10.0.0 runtime. The new interface uses a bounded static binary procedure-acquisition language, separate assessment and operator admission, and a read-only advisory handoff to the existing versioned Wave 19 change contract. External AI providers remain optional BlackFox facilities, not dependencies of the Zero learner. BlackFox can still run its original gateway without invoking the cognitive engine or installing neural libraries.

### Executed path

1. A trusted host supplies explicit training and calibration observations for a finite task. No target label is passed to the prediction interface.
2. `engineering.worker.run_experiment` runs the original Zero lifecycle in a subprocess with a fixed data protocol, stripped environment, temporary working directory, time and input/output checks. The `CognitiveLab` API is an in-process research alternative. Neither is an OS sandbox against a malicious Python process.
3. Zero's `Lifecycle.acquire_round` synthesizes closed, content-addressed table programs and may reuse earlier learned programs. The candidate contains the usable bank, alias map and hash-linked experimental events, not execution permissions.
4. `engineering.verification.assess` uses a separately implemented table interpreter to replay all input combinations against verifier-provided reference observations. Its signed assessment covers the candidate hash, reference rows and results. Independent code does not mean independent personnel, calibration, or scientific review.
5. `AdvisoryRegistry` requires different verifier and operator Ed25519 keys. Operator decisions bind scope, epoch, exact candidate, assessment and expiry; admission is atomic and persists across restart. Quarantine revokes the active advisory snapshot; restoring a prior snapshot requires a new operator decision and a valid assessment. The registry is not a substitute for the operational authority store. Its directory and keys must be externally protected; it is not tamper-proof against privileged file replacement or clock manipulation. Offline `recommend` can evaluate a historical signed snapshot; use the registry for current advisory status.
6. `verification_proposal` binds an advisory digest into the Wave 19 artifact hash and checks the existing plan and verification contracts. The authorized host must explicitly submit the proposal to `/v1/operations/propose-verification`. The learner neither holds gateway credentials nor invokes the endpoint. This helper is a formatting and contract check. With the optional cognitive gate configured, primary managed plans additionally require a signed current-epoch registry permit; otherwise existing external proposals remain valid.
7. Existing Wave 19 controls govern the operational decision, independently signed outcome criteria and rollback/closure. The integration test exercises denial before human approval, approval, dispatch to a local test provider, independent outcome evidence, closure and detached verification. No real system is controlled.

### Reproduce locally

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q tests/engineering tests/autonomy/test_wave20_handoff.py
python examples/wave20/run.py --output wave20-proof
python examples/wave20/verify.py wave20-proof/proof.json
```

`run.py` demonstrates cumulative acquisition of a two-slot predicate from a learned single-slot predicate, 72 exhaustive verifier checks, explicit separate admission, a six-candidate thermal investigation, learned disagreement triage and quarantine. Demo keys are generated locally; there is no claim of independently provisioned trust roots. The analytic and backward-Euler models both implement the same declared lumped thermal energy balance; agreement cannot validate the underlying physical model. With a 300 K ambient and initial temperature, 100 W load, 200 J/K capacity, 600 s duration, 330 K limit, and a 0.25 K guard band, 4 W/K is the minimum feasible conductance in the enumerated set of 1 through 6 W/K. The objective and input assumptions were developer-defined. The thermal solver is host engineering code; Zero learns the disagreement predicate, not thermodynamics.

For optional neural interoperability, install `numpy==2.3.5` and `torch==2.10.0` using the upstream CPU wheel index if desired, then run `python -m pytest -q tests/engineering/test_neural.py`. The comparison trains both Zero's custom MLP and PyTorch from the same initialization on locally supplied XOR observations; it measures prediction agreement, not neural superiority or independent generalization. The optional backend cannot approve an advisory.

### Numeric design advisory continuation

A separate bounded numeric path now fits standalone conditional arithmetic models with Zero, generates finite configurations against structured limits, and computes an independently replayed Pareto study. It neither creates a signed binary admission nor bypasses the gateway. See [numeric design](wave20-numeric-design.md) for the exact interfaces, evidence and remaining limitations.

### Cumulative development continuation

The bounded `AcquisitionJob` and `develop` interfaces offer unresolved tasks against one frozen prior bank per epoch, enforce declared static probe budgets and stop when no new capabilities are acquired. A separate conventional recovery function can propose a raw decision tree from already recorded observations when the width-two learner fails. A verified prior snapshot is required, the original candidate is unchanged, and a new exhaustive signed assessment and ordinary operator admission are mandatory. See [cumulative development](wave20-cumulative-development.md) for the two-layout experiment, negative outcomes and accounting.

### Security and scope boundaries

- All external reference observations and their calibration are supplied by trusted roles. False references can still cause wrong conclusions. A static binary contract can be exhaustively checked but cannot stand in for a changing physical environment.
- The verifier admits bounded static tables, raw decision trees and static M2 instruments after complete replay. Other inherited Zero mechanisms are retained as research source, not automatically promoted. The raw-only tree remains a strong control.
- Independent operator keys and registry storage must be isolated from the learner by deployment controls. Process separation is not a secure OS/network sandbox. No claim of privileged-host tamper resistance, trusted clock, external ledger anchoring for this new registry, or production readiness. See the [continuation hardening documentation](wave20-hardening.md) for Linux process limits and the optional container backend.
- A quarantined advisory cannot be generated from the active registry, but previously exported advisories are historical records; the optional configured cognitive gate enforces the current registry epoch and exact signed operation binding at dispatch. Without this configuration the original Wave 19 behavior remains. The gateway's existing requirements, approval and evidence controls remain authoritative.
- A verified learner may be no better than a conventional learner. The full raw control solves the finite dual-disagreement task; no cross-domain superiority is established. No AGI claim.

See the [development contract](wave20-development-contract.md), [validation evidence](../validation/wave20), [upstream Zero source notices](../research/ix-zero-v10/NOTICE.md) and [publication review](wave20-publication-review.md).

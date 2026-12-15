# Continuous grounded semantic investigation

The standard-library-only `ContinuousMemory` / `Investigation` implementation is an additional native semantic interface, not a replacement for the historical `SemanticMemory` API or predictive-state grounding engine. The host invokes it through Python or `python -m ix_zero.continuous_cli`. It learns executable role-relative transitions from structured object attributes and opaque action words. It is not an unrestricted natural-language parser or arbitrary host executor.

## Protocol

1. `begin`: submit two to 128 fresh labelled transitions under an opaque name with optional `radius` (authorized intervention magnitude) and `seed`. Same-name revision is allowed after an audit or abandonment; schema changes require a different identity. Existing component knowledge is provisional until revalidation.
2. `advance`: give a `grant` with `queries`, `work`, and optional `probe_count`, `polynomial`, `piecewise`, `reuse`. The learner proposes input worlds; the host independently measures them. Candidate work is a conservative proxy, not elapsed CPU time. An exhausted investigation can receive another grant. The expression vocabulary and representation families are authored; coefficients, threshold guards and branch choices are inferred.
3. `freeze`: returns scope committing to the candidate components and development vector/label evidence. Host authority signs fresh input/output rows under two registered, distinct provenance roots. Use `encode` and `encode_world` from `ix_zero.continuous_semantics` and `sign_measurements` from `ix_zero.adaptive` on the observer side. `audit` authenticates scope and signatures, rejects repeated/overlapping feature vectors even when entity names differ, and promotes each component only on unanimous agreement. Partial promotion is possible. A frozen scope is canceled by new development evidence.
4. `predict`: returns a complete world prediction only if all required components are active, dependencies usable and no revision pending. `partial_prior_predictions` is not a full current-world prediction. `plan` searches with audited complete transition models. `invariants` reports exact polynomial coefficient identities for the acquired expressions, not proofs that the environment follows them.
5. `monitor`: host schedules a skeptical monitoring window, learner chooses interventions including repeated sentinels and joint variations. A contradiction withdraws the affected components and dependent concepts. A supported local change with at least two measurements automatically starts a same-name investigation. Nonlocal/schema effects are a representation gap. A consistent window does not prove stability.
6. `reinvestigate`: after an incomplete audit, generate new development observations and retain earlier development rows, not the audit labels; the next audit requires fresh evidence. This assumes a continuing regime provisionally; a real change may require restarting with fresh measurements rather than retaining conflicting history. `abandon` retains the investigation ledger without promoting a draft.
7. `ledger` / `save_ledger` export full history, including signed audit receipts, challenge observations, rejections and withdrawn dependencies. `save_checkpoint` stores a hash-bound journal; `--checkpoint` replays commands and measurements without contacting the live environment and verifies signed audit receipts against the host-supplied authority. `--expected-head` checks a separately retained hash. A hash alone is not authentication of the host or proof of true external measurements.

### JSON-lines example

```json
{"command":"begin","name":"tal","train":[[[{"a":{"x":3},"b":{"x":1}},["a","tal","b"]],{"a":{"x":3},"b":{"x":3}}],[[{"a":{"x":2},"b":{"x":5}},["a","tal","b"]],{"a":{"x":2},"b":{"x":2}}]],"options":{"radius":30,"seed":7}}
{"command":"advance","name":"tal","grant":{"queries":24,"work":10000000}}
```

During the second command, the host receives `{"event":"experiment_request","input":...}` and supplies `{"observed":...}`. No actions are performed outside the host measurement adapter. After `freeze`, supply `{"command":"audit","name":"tal","receipts":[...]}`. Use `--authority` with a host-only JSON file mapping observer names to `key_hex` and `roots`. Do not put real observer keys in the public repository. The test fixture keys are synthetic and public.

`--journal-limit` is a host byte grant. The engine remains limited to bounded integer object worlds, up to six role-relative fields, authored symbolic/linear/quadratic/guarded families and explicit work and measurement grants. See [research results](RESEARCH_V7_CONTINUOUS.md) for failure conditions.

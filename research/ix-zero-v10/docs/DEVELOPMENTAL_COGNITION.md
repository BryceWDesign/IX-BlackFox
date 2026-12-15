# Developmental cognition — v8.0.0 research candidate

## Scope

A bounded experiment in developing better acquisition processes. Existing v7 mechanisms remain intact; this extension provides actual typed translation between learned predictive world models, a finite instruction interpretation family, continuous local state transitions, structural synthesis and contingent planning. Not a complete common cognitive substrate. No pretrained model, external inference service, new runtime dependency or external implementation is incorporated.

## Mechanisms

- `developmental_inquiry.ProbeSpace`: explicit competing hypotheses and predicted probe outcomes; constructs finite conditional experiment programs by minimizing worst cumulative probe cost, then aggregate cost. Outcomes are requested from the host, never obtained by inspecting hidden truth. Unique survivors remain provisional. Distinguishes budget exhaustion, non-discrimination and a prediction outside the candidate family.
- `AcquisitionMemory`: constructs integer combinations of four authored probe-partition/cost features from earlier optimal-policy search. This is a limited acquisition-procedure experiment, not autonomous invention of primitives. The learned rule failed to outperform the best simple cost-aware control; default workspace inquiry does not use it. `experimental_strategy: true` explicitly enables it for developmental comparisons.
- `semantic_bridge.SemanticBridge`: learns bounded token-to-action sequences and forward/reversed compositional order from observed demonstration trajectories against an audited predictive model. The learner receives no lexical translation or hidden-state ID. Generates new demonstration requests when candidate meanings disagree. Unseen vocabulary, ambiguity, partial input and unaudited interpretations cannot produce executable actions. Translation and model identity are bound to fresh signed audits. Contradiction or a withdrawn dependency disables use. The hypothesis family does not learn arbitrary grammar, context-dependent meanings, or ordinary language.
- `numeric_bridge.NumericBridge`: projects a partial, audited continuous transition episode into role-relative structural observations. It constructs candidate terms using existing structural operators; observed values contribute candidate literals. Fresh, scoped audit checks reconstructed full-world consequences, including retained continuous components. If successful, predictions combine retained and newly audited components; the underlying historical continuous workspace is not silently rewritten. A parent revision or conflict disables the bridge. An unresolved search is not automatically a representation proof.
- `contingent_plan`: computes finite observation-conditioned policies over a set of possible model states, within a horizon and work grant. A policy succeeds only if every branch reaches the learned goal. It is a model proposal, not externally verified action execution.
- `DevelopmentWorkspace`: hosts the preceding mechanisms and existing adaptive, continuous and predictive-grounding interfaces. Diagnoses recorded unresolved scopes and initiates a bounded next experiment; checkpoints replay commands and measurements through original verification rules. This scheduler operates only within initiated episodes. It does not autonomously discover open-world goals, access arbitrary tools, establish trust roots, or invent new permissions.

## Host interface

`python -m ix_zero.development_cli --authority /path/to/host-registry.json` uses the existing host authority format (`key_hex`, `roots`). Keep registry secrets external to the project. Without a registry, development is possible but promotion cannot be authorized. Each request is a JSON object on stdin; the service returns a result or an experiment request. For an authorized experiment, supply `{"observed": ...}`; for refusal supply a different object or close the channel. Observation callbacks are host-mediated; the learner does not control the oracle or execute plans. A host must enforce access, cost, timeout and authorization beyond the local computational grants.

The `grounding`, `continuous` and `adaptive` commands wrap their existing command objects as `request`. Example:

```json
{"command":"grounding","request":{"command":"begin","key":"world-1","actions":["vex","nup"],"seed":7}}
{"command":"grounding","request":{"command":"learn","grant":{"queries":2500,"actions":50000,"work":500000,"horizon":28}}}
{"command":"grounding","request":{"command":"freeze"}}
```

The host separately obtains fresh signed `audit` receipts for the frozen scope. Then:

```json
{"command":"language_begin","expansion":1}
{"command":"language_fit","demonstrations":[[[["opaque"],[]],["initial","after"]]],"work":10000}
{"command":"advance","grant":{"queries":4,"work":100000,"probe_work":4096}}
{"command":"language_freeze"}
```

`language_audit` accepts fresh receipts for `[tokens, history] -> observed trajectory`, not a supplied action translation. `language_compile` takes `input: [tokens, history]`; `partial: true` returns a provisional hypothesis without actions. `language_challenge` accepts `input` and `observed`. A `belief_plan` request takes `observation`, `goal_observation`, and `grant: {horizon, work}`. The caller separately verifies execution in the authorized environment.

For numeric transition recovery, use the continuous wrapper to begin, learn, freeze and audit a partial model. `advance` can identify the missing component and initiate structural search without being given an equation. `numeric_freeze` and `numeric_audit` take `name` and `receipts` as appropriate; input encoding and world encoding are the existing continuous audit format. `numeric_predict` takes `name`, `state`, `words`; `numeric_plan` takes `name`, `start`, `goal`, `grant: {depth, work}`. `numeric_challenge` takes `name`, `input`, `observed` and withdraws contradicted combined predictions. Old intact components remain under their original evidence record.

`diagnose` reports bounded unresolved scopes and their evidence; `ledger` exports the journal. `save_checkpoint` takes a host-authorized destination; `--checkpoint` and `--expected-head` replay it. The hash detects accidental modification; only a separately retained expected head and trusted observer registry establish the intended identity. Do not treat an arbitrary untrusted checkpoint as safe to replay without host limits. Checkpoints replay local measurements, not live effects.

## Frozen research results

`tools/development_campaign.py` ran six language worlds (cycle/branch), four numeric worlds (remainder/XOR), eight contingent planning fixtures and 24 acquisition spaces. The protocol and source identities were frozen before scoring. The language arm used 15 additional learner-proposed demonstrations across six worlds, then 48 held-out phrases per world; passive controls got the same initial demonstrations and separate audit but did not get additional measurements. Active: 288 correct, zero wrong, zero abstentions. Passive: zero correct, zero wrong, 288 abstentions. This is a controlled action-language problem, not a test of unrestricted meaning acquisition.

The four numeric worlds used the same continuous initial training and development measurements. The continuous-only arm abstained on all 192 held-out cases. The bridge used 889,878 additional candidate-input evaluations plus a separate ten-case audit per world, and scored 192 correct, zero wrong. No matched-work superiority claim. Some of these families were motivated by known prior representation gaps; the seeds and scored cases are new, not independent authored families.

The eight planning fixtures require conditional action selection after an observation because a fixed two-step sequence cannot achieve the goal from both possible initial states. The policy was checked against the actual fixture transition function from both possible starts, 16/16 achieved. These eight renamed fixtures share one structure.

Acquisition training used 16 binary prediction spaces and exact planning over 779 development decisions; the four-feature rule `[1, 1, -1, 1]` was selected after 4,541 policy-search expansions and 2,833,584 feature evaluations. All arms identify all 96 possible targets in each test family. Summed probe costs:

| Method | Binary (12 spaces) | Ternary (12 spaces) |
|---|---:|---:|
| Largest-bucket greedy | 1432 | 1552 |
| Squared-bucket greedy | 1432 | 1552 |
| Cost only | 969 | 652 |
| Cost balanced | 948 | 653 |
| Learned valuation | 968 | 673 |
| Exact worst-cost policy | 989 | 696 |

The exact policy optimizes worst cost first, not mean cost, so its aggregate is not necessarily minimal. The learned policy does not beat the strongest simple control in either family and adds substantial development cost. It is therefore not the default. These finite partition results are not evidence of general learning-method invention.

`tools/development_challenge.py` evaluated fresh division, nested, corruption-design and nonlocal fixtures. Each returned 32 abstentions, zero wrong. The first three could not synthesize a draft under the specified grant; the nonlocal transition was rejected by the local schema. The corruption fixture did not reach the signed audit, so it is a failed test of corruption resilience, not a successful defense. A context-dependent lexical meaning failed audit and an impossible goal produced no policy. Results are retained without tuning the original protocols against their held-out labels.

## Limitations and next research gates

- Cross-representation successes use existing primitive sets and deterministic authored worlds. They are not proof of arbitrary representation invention or a full cognitive architecture.
- The current lexical bridge supports a finite action-expansion hypothesis family, not general semantics, contextual grammar invention, self-directed document understanding or speech processing.
- The finite inquiry mechanism can build a conditional policy, but transfer of a learned acquisition method did not beat simpler controls. That gate remains open.
- External evidence, independent observer/source provenance, genuine open-world inquiry, robust stochastic/causal learning, longer horizon strategies, goal formation, full multi-engine exchange and self-improvement remain open. The current candidate must not be described as a completed developmental AGI research release.
- Old v7 verification runs against exact reconstructed historical bytes. Use `tools/reconstruct_v7.py --verify` rather than applying frozen v7 source hashes to an intentionally changed v8 tree. No historical raw evidence was overwritten.

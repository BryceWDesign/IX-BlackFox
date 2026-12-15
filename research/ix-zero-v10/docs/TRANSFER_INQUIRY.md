# Experience-derived structural inquiry

The developmental workspace can learn an executable structural law from observations, abstract its input roles into a reusable production, and bind those roles to different input representations in later investigations. This is finite structural synthesis, not unrestricted invention of representational primitives. A new input representation is constructed from permitted projections and sequence operations; the learner does not receive a target equation.

## Interface

`python -m ix_zero.development_cli` uses `FactorizedWorkspace`, a subclass of `CognitiveWorkspace`, extending the existing initiative workspace and its replayable journal. The host registers authorized observation sources and their unlabeled input pools:

```json
{"command":"inquiry_register","key":"sensor","pool":[[1,2],[3,5],[7,9],[11,4],[15,8],[21,6]]}
```

A pool must contain 6–256 distinct bounded structural inputs. An inquiry ordinarily needs at least eight development observations before a candidate can be frozen; use a larger pool for a learnable task. The optional `reuse` mode is `abstract` (default), `exact` or `none` for controls. The experimental `factorized` and `factorized_fresh` modes are described in [conditional development](CONDITIONAL_DEVELOPMENT.md). They did not outperform the prior portfolio overall, so the default is unchanged.

A generic initiative grant can select the next source and observation:

```json
{"command":"initiative_tick","grant":{"queries":12,"work":180000,"actions":128,"horizon":32,"allow_structural_inquiry":true,"allow_monitor":true,"allow_revision":true}}
```

The host receives `structural_measurement` with a source identifier and selected input, and returns `{"observed": ...}` only if permitted. An unavailable or denied observation is recorded, not invented. The scheduler prioritizes pending authorized sources; it does not create an unrestricted research agenda or obtain new permissions. The structural work grant meters candidate-input evaluations and does not measure wall time, energy or the cost of obtaining an observation. When a candidate is available, `inquiry_freeze` (with `key`) establishes an audit scope; `inquiry_audit` (with `key` and `receipts`) requires fresh disjoint observations from two registered provenance roots. No candidate prediction is exposed as an acquired law before audit. The audit partition cannot be used as development evidence. The host registry and signatures authenticate fixture provenance claims; they do not prove actual observer independence.

`inquiry_predict` takes `key` and `input`. `inquiry_inventory` exposes source status, measured work, acquired terms, derived productions and recorded provenance identities. `inquiry_challenge` takes `key`, `input`, and a trusted fresh `observed` value. A contradiction withdraws the prior model, starts a new developmental scope, and retains the old term only as a hypothesis for repair. Independently audited target terms remain usable if their source law changes, because they are self-contained and independently checked rather than calls to the withdrawn source.

If idle monitoring is authorized, the learner selects an under-checked input and obtains three repeat observations. A single disagreement with two confirmations is recorded as an isolated disagreement; unanimous contradiction withdraws the law; unresolved disagreement quarantines predictions and its production. This is a bounded repeated-measurement heuristic, not general noise, causal-change or observer-independence inference.

## Learning-method transfer and alternative construction

The learned production is an operator expression with role and literal slots. It is derived from an audited executable term, and subsequently instantiated using views of target inputs. Exact program reuse and fresh synthesis are available as ablations. After the first campaign exposed negative transfer, the revised portfolio grants acquired productions a bounded initial search allocation. Failed searches alternate between fresh structural search and the existing native expression synthesizer. The resource-allocation rule is authored; the production itself is acquired from observations. The portfolio does not claim that its scheduling policy was autonomously invented.

An audited law can support a goal-directed proposal using authorized input axes rather than a supplied answer menu:

```json
{"command":"inquiry_objective","key":"sensor","goal":12,"axes":[[1,2,3,4],[5,6,7,8]],"choices":{"A":[1,5],"B":[2,6]},"work":100}
```

The learner evaluates offered choices, constructs new combinations from legal axes when necessary, and returns a proposal, a budget limit, unresolved model coverage, or a bounded no-model-solution outcome. It does not imply permission to perform an external action. The host can verify the proposed combination against actual observations.

## Frozen comparisons

The initial campaign, `results/v8_transfer/`, contains two independently acquired source instances of a structural relation and 24 target tasks in six authored families, each evaluated against three arms. Source laws are not supplied to the learner; the host supplies requested observations, and a separate scorer tests held-out inputs. The unbalanced first solver is preserved exactly under `originals/`; the initial negative outcomes are retained.

| Target arm | Audited models | Correct / 576 | Wrong | Candidate-input evaluations |
|---|---:|---:|---:|---:|
| No reuse | 12/24 | 288 | 0 | 10,244,748 |
| Exact reuse | 12/24 | 288 | 0 | 8,407,298 |
| Initial abstract reuse | 16/24 | 384 | 0 | 5,587,228 |

The initial abstract arm succeeded on role reordering, word-sequence length, nested input records and a composed law, but failed on all four unrelated-law tasks that fresh search solved. It failed to recover a changed law after detecting the contradiction. These results motivated bounded allocation and retaining revoked terms as developmental hypotheses.

The follow-up campaign, `results/v8_transfer_confirmation/`, freezes fresh seeds in eight authored families/variants, including two new composition/context variants. It compares the original abstract mechanism on the very same fresh target partitions with the revised portfolio, exact reuse and no reuse. The source acquisitions, pool sizes, audit sizes and grants are fixed before scoring.

| Target arm | Audited models | Correct / 384 | Abstained | Wrong | Verified goal proposals / 16 | Candidate-input evaluations |
|---|---:|---:|---:|---:|---:|---:|
| No reuse | 6/16 | 144 | 240 | 0 | 6 | 7,283,315 |
| Exact reuse | 6/16 | 144 | 240 | 0 | 6 | 6,348,208 |
| Initial abstract reuse | 8/16 | 192 | 192 | 0 | 8 | 4,957,210 |
| Revised portfolio | 10/16 | 240 | 144 | 0 | 10 | 4,555,282 |

The two source acquisitions cost 233,676 candidate-input evaluations and 16 development queries in total. If this acquisition cost is charged in full to the revised target arm, its evaluation count is 4,788,958, versus 7,283,315 for no reuse. Target-only work is not a complete resource-cost comparison: actual source and target measurement costs, wall time, audit cost and energy are not matched or measured per arm. There are 16 paired target tasks, not 384 independent tasks. A fixed-development-data control using the previous native structural workspace solved three of eight first-replicate tasks (72/192 correct), including one conditional task the revised portfolio could not solve. This control is not a head-to-head comparison with the whole prior release.

All ten revised goal proposals were checked against the fixture law, rather than scored merely for syntax. The six other tasks abstained. The revised portfolio solved both unrelated cases in the confirmation; the initial abstract arm solved neither. Exact reuse was substantially cheaper on the composed numeric relation. The conditional, reordered-context and text-composition families remain unresolved. In a separate same-source monitoring episode, the learner retained the model after an isolated outlier, withdrew it on persistent contradiction, proposed a revised law from fresh observations, passed a fresh disjoint audit and predicted 24/24 unseen inputs correctly; the initial solver abstained on all 24 after detecting its change.

All results are project-authored controlled diagnostics. The generated roots are fixture observer identities, not proof of independent real-world provenance. These results support bounded acquisition and transfer of a reusable structural production and a correction of one negative-transfer problem. They do not establish generally superior learning, unrestricted representation invention, independent research agenda formation, general language understanding or AGI.

Run `python tools/verify_transfer_evidence.py` for record integrity, `python tools/verify_transfer_evidence.py --replay-initial` to reconstruct and replay the exact first solver, and `python tools/transfer_confirmation.py --check` to replay the revised comparison. Existing historical experiments are not overwritten.

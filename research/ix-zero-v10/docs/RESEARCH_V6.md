# V6 research: adaptive inventive cognition

This is a bounded research candidate, not AGI. The objective is to discover valid alternative methods when existing mechanisms fail, rather than memorize a benchmark or imitate a hacker persona. Preserve authorization, hard constraints, independent evaluation and evidence integrity. Never treat unauthorized access or answer leakage as problem solving. No external inference model is called by the new learner.

## Implemented mechanisms and boundaries

- `inventive.py`: shared integer/role-relative expression search, generated iterative fallback, reusable audited macros, candidate-cost ordering, disagreement-guided probes, declared-provenance audit, sign-pattern scope requests, fresh-evidence revision, dependency invalidation and finite planning. Search is bounded by an authored DSL, supplied schemas, 1–4 numeric inputs, finite budgets and a host observation interface. Invocation cost is not total expanded program size; both are recorded. A sign pattern is a heuristic scope indicator, not a proof. New observations are needed for revisions; no autonomous modification of evaluator or Python source.
- `coupled.py`, `unified.py`: coupled model inquiry uses disagreements first and novel contexts/order profiles if models agree. Consensus can still be wrong. The `ucquery` command and `advance` expose this path.
- `grid_portfolio.py`: training-only leave-one-out selection among existing grid learners, no new task-shaped grid features. Ties require consensus. This does not establish external grid generalization.
- `reframe.py`: search for finite-graph alternatives that minimize soft-assumption relaxation; hard exclusions remain binding. Not unrestricted creative reasoning.
- `mirror.py`: read-only syntax/declaration map plus observed weaknesses and heuristic requests. Request frequency is not calibrated and may include historical requests. No semantic self-comprehension or autonomous source rewriting.
- `audit.py`: optional `independent_unanimous` mode on existing audit paths, plus strict declared-root checks in inventive synthesis. Declared roots are not authenticated causal independence. Legacy modes remain available for backward compatibility and retain their known risks.
- `research_workspace.py`: native machine interface (`invent_inquire`, `invent_revise`, `invent_predict`, `invent_challenge`, `invent_plan`, `architecture_mirror`, `grid_portfolio`, `route_reframe`); typed dispatch remains authored. Checkpoint format 5 reads earlier formats. See focused tests for exact packet examples.

## Executed campaigns

Run from repository root:

```sh
python -m ix_zero.inventive_experiment --seed 620100 --trials 12 --check --output results/v6/primary.json
python -m ix_zero.inventive_experiment --seed 621100 --trials 12 --check --output results/v6/confirmation.json
python -m unittest discover -s tests -v
```

The two campaigns use authored related task families, disjoint held-out inputs, synthetic observation sources and explicit candidate/query limits. These are not blind external evaluations. The transfer ablation removes prior acquired macros at the same target candidate cap; prior source acquisition has a cost, so end-to-end compute is not matched. Iterative ablation disables the loop representation; it is not a competitive synthesis benchmark. The coupled control selects an observation by seeded random choice (`random.Random(seed+1).choice(candidates)`), not fixed-order inquiry; realized computation can differ. The original report mislabeled the control; numerical results are unchanged. All predictions, queries, candidates, audit votes and failures are in the raw JSON.

| Diagnostic (correct / wrong / abstained) | Primary | Confirmation |
|---|---|---|
| Transfer with acquired macro | 288 / 0 / 0 | 264 / 0 / 24 |
| Transfer without macro | 0 / 0 / 288 | 0 / 0 / 288 |
| Iterative fallback | 528 / 0 / 48 | 576 / 0 / 0 |
| No iterative fallback | 0 / 0 / 576 | 0 / 0 / 576 |
| Signed shift, before new labels | 11 / 0 / 229 | 12 / 0 / 228 |
| Signed revision (conditional on prior promotion) | 264 / 0 / 0 | 288 / 0 / 0 |
| Coupled active inquiry | 41 / 7 / 144 | 16 / 0 / 176 |
| Coupled seeded-random control | 37 / 7 / 148 | 0 / 0 / 192 |

Revision denominator is 11 and 12 eligible runs respectively, 24 fresh held-out cases per run; not all original trials. An earlier scope pilot returned 12 correct and 28 wrong on 40 signed-shift inputs. The scope guard mostly abstains, then new labeled examples allow revision. The pre-novelty primary record preserved 25 correct, 7 wrong, 160 abstentions and no queries in both coupled arms. Novelty fallback permits 12 queries per arm but does not eliminate wrong predictions. Development results are retained, not represented as prospective confirmation.

Both campaigns contain the audit negative controls: single-source false promotion, one contradictory observer and shared declared source root were rejected in the hidden regime. All corrupted observers falsely declaring distinct roots still promoted the wrong program, yielding 24 wrong predictions in each campaign. Actual independence is not proven. The clean ordinary case promotes; clean hidden-regime evidence rejects the wrong hypothesis. No claim that correlated corruption is solved. These results use simulated roots; the strict policy is not the universal default of legacy interfaces.

## Claude's critique and independent evidence

- `tools/frozen_arc.py` freezes solver hashes and samples seeded task IDs before loading task contents. Excludes the six previously documented tasks. The worker receives training examples and unlabeled test inputs; external runner scores exact predictions. The plain bounded enumerator and existing object and relational solvers have a shared candidate cap, not equal compute. The runner's protocol was tested using a synthetic fixture. Actual external sample of 50 could not be executed because upstream corpus retrieval failed (see `results/v6/arc-external-blocked.log`). Obtain an unmodified ARC-AGI training directory and run `python tools/frozen_arc.py PATH/data/training --count 50 --seed 620060 --selection results/v6/arc-selection.json --output results/v6/arc-external.json`. Public task IDs cannot prove complete absence of past exposure. Do not tune against this frozen test after seeing results; use another independent sample for future confirmation. No new ARC score is asserted. The previous 3/6 includes two exposed repairs and no net relational gain over object solver on the three new tasks.
- DreamCoder and PushGP actual comparisons remain unrun. Live external web retrieval remains blocked by network access. No proxy claims substitute for execution.
- `tools/donor_inventory_v6.py` and `results/v6/donor-inventory.json` preserve source-file hashes and declaration inventories from all three supplied archives: 182 Sally source members (16 direct vendored counterparts), 15 BlackFox-AGI and 20 IX-AGI members. This is a structural inventory, not semantic parity. Native Sally suite produced 1091 passing progress markers; no separately captured exit status. Julia/Ada toolchains unavailable; no native four-way consultation. Existing vendor files and notices preserved. No new donor code was copied.

## Thirty-objective traceability ledger

Status describes the new candidate, not a completion percentage. All research objectives remain subject to independent verification.

| # | Objective | Status / evidence / missing bridge |
|---|---|---|
| 1 | Autonomous representation invention | Partial: bounded expression/loop candidates; independent new representation grammar open. |
| 2 | Unified cognitive representation | Partial: shared integer and role-relative schema; full architecture-wide semantic representation open. |
| 3 | Autonomous mechanism selection | Partial: loop fallback and training-only grid portfolio; typed dispatch remains. |
| 4 | Cross-mechanism problem solving | Partial: macro transfer and action planning; broad cooperation open. |
| 5 | Generalized active inquiry | Partial: coupled and inventive query paths; wrong predictions persist. |
| 6 | Autonomous problem decomposition | Limited: role projection, factored outputs, finite planning; compound open-world decomposition open. |
| 7 | Advanced architectural self-model | Partial: AST map, runtime requests; no complete semantic model. |
| 8 | Native source-code comprehension | Open: syntax inspection only. |
| 9 | Autonomous cognitive diagnosis | Partial: scope and evidence requests, structural mirror; no general causal diagnosis. |
| 10 | Autonomous prerequisite discovery | Partial: requests new observations and representation alternatives; no general capability discovery. |
| 11 | Independent mechanism invention | Partial: executable programs in authored DSL; new architecture/grammar invention open. |
| 12 | Architectural self-improvement | Open at architecture level; bounded program revision only. |
| 13 | Continuous cognitive development | Partial: retained journal and skills; no continuous autonomous research loop. |
| 14 | General natural-language understanding | Open; retained controlled language. |
| 15 | Independent grammar acquisition | Retained bounded prior work; broad acquisition open. |
| 16 | Ontology/world-model construction | Open generally; schema supplied. |
| 17 | Broad cross-domain transfer | Partial: authored analogous scalar/action tasks; unrelated domains open. |
| 18 | Causal adaptation | Partial: fresh-evidence revision; causal discovery in unfamiliar worlds open. |
| 19 | Creative reframing | Partial: finite graph, soft assumption relaxation; open-world reframing open. |
| 20 | Long-horizon planning and goal formation | Limited: finite action planning (depth cap 8), retained earlier goals. |
| 21 | Lifelong developmental memory | Partial: checkpoint replay and dependency withdrawal; broad long-term retention open. |
| 22 | Donor capability parity | Inventory only; per-capability parity and ablation incomplete. |
| 23 | Native multi-architecture communication | Blocked: native Julia/Ada requirements absent. |
| 24 | Complementary cognitive collaboration | Open: internal transfer is not cross-donor superiority. |
| 25 | Autonomous Internet research | Blocked: live external retrieval not demonstrated. |
| 26 | General software/Windows comprehension | Open: retained prior local Chromium experiment only. |
| 27 | Autonomous tool construction | Partial: bounded DSL executable programs; general software construction open. |
| 28 | Epistemic reliability | Partial: strict optional source policy; fraudulent independent declarations still fail. |
| 29 | External benchmarks and competing architectures | Runner protocol tested; real 50 ARC tasks, DreamCoder/PushGP still unrun. |
| 30 | Independent general-intelligence evaluation | Open: authored campaigns and local tests are not independent AGI evaluation. |

## Next missing bridges

Representation-independent discovery and semantic self-understanding require new mechanisms, not a higher test count. Coupled learners can share mistaken priors; novelty exploration is insufficient. Seek independent evidence provenance (authenticated derivation DAGs and genuinely different measurement methods), test calibration on unknown task distributions, and design independent hidden evaluation before further tuning. Native donor runtimes and actual independent external evaluation are necessary to establish parity and collaboration benefits. Unrestricted program synthesis, broad domain transfer and autonomous source-level improvement have not been demonstrated. Keep experiment authorization, independent evaluator, resource limits and human approval of architectural changes outside the candidate's modification scope.

## Unpublished 6.0.0 representation growth continuation

See [the continuation report](RESEARCH_V6_REPRESENTATION_GROWTH.md) for the new native joint conditional learner, active inquiry, acquired callable productions, argument-binding search, checkpoint/dependency behavior and raw evaluation. This materially advances objectives 1–5, 9–11, 17, 21 and 27 within a finite typed domain; the original broad scientific objectives remain open. None of the 30 objectives is reclassified as unrestricted or generally solved. Earlier evidence remains unchanged. The new version retains the original 6.0.0 package and license grant scope.

## Structural representation and experiment-generation continuation

The latest 6.0.0 iteration advances objectives 1–6, 9–11, 13, 16–19, 21 and 27 within a finite structural computational domain. It adds variable-length/nested tree induction, inferred recursive decomposition, alternative alignment, flat-to-structural executable knowledge transfer and generated measurement requests. The native Mirror receives structural search failures; the interpreter and checkpoint record dependencies and withdrawals. See [structural research](RESEARCH_V6_STRUCTURAL.md) for exact results, ablations and resource limits. Generated-probe selection fails on the zero-filter diagnostic even after three requests, and prefix-scan synthesis remains unsupported in the measured search. General stateful recurrence induction, non-greedy counterexample design, semantic source understanding, unrestricted representation/architecture invention, broad independent transfer and continuous open-world autonomous development remain unresolved. The 30 objectives are not declared complete. The release version and license remain 6.0.0.

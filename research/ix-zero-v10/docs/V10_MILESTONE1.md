# Milestone 1: evidence-first readout and executable capability foundations

Private v10.0.0 engineering candidate. The locked research objective is in `V10_ROADMAP.md`.

## Baseline custody and implementation

The supplied final v9.0.0 ZIP has SHA-256 `55214ccd5299fd8d030682d1622822638e52fa9d3435ec8e91d28c73df5953ae`. All 1,086 manifest entries were verified before work. The user supplied a successful Git push from `35dd524` to `cbf93b5`; no new hosted CI run or remote inspection is claimed here. `tools/reconstruct_v9.py` can restore all 1,086 v9 payloads and the original manifest. Earlier historical checks run on that exact restored tree rather than changed v10 metadata. The prior runtime and its solver modules are preserved byte for byte.

- `evidence_v10.py`: calls the existing exact finite binary support inspection and exposes measured/entailed values separately from grammar-dependent proposals. Contradictory calibrated evidence blocks knowledge readout. This is an opt-in adapter, not a silent replacement of v9 output or a general open-world certainty test.
- `capability_v10.py`: bounded executable grid programs (17 authored unary operations, identity, compositional sequences and fitted color mappings), capped expanded length, deterministic budget, actual attempted-candidate and execution counters. Macros are content-addressed flattened compositions retained from a precommitted source validation. A macro is a candidate on new inputs and must fit new demonstrations. Expanded instructions count toward complexity/work, so aliasing a program does not make it magically cheaper. There is no automatic trust or arbitrary executable host code. Unexamined hypotheses may disagree even if examined minimum-cost candidates agree; direct known inputs retain their measured labels.
- `neural_v10.py`: explicit custom NumPy MLP gradient training with random initialization; parameter transfer into CPU PyTorch for autograd/SGD; transfer back into the custom engine. Source labels are actual successes/failures of executable program candidates on held-out source demonstrations, not external model labels or public evaluation test outputs. This is an authored 66-input, 16-hidden-unit model, not autonomously constructed neural architecture. Parameters are serialized as numerical data, not executable objects. It only reorders candidates. Ranking cannot remove an alternative from the candidate bank, though the evaluation cap leaves candidates unexamined.
- `relational_bridge` invokes the actual unchanged v9 relational solver and combines the two conditional proposal streams, withholding on conflict. `compose_relational` also executes candidate prefixes on the raw demonstrations and test inputs before calling the unchanged v9 relational solver; it preserves each prefix and call record and uses the original demonstration outputs. These APIs create a real connection to the inherited grid solver, but do not integrate all v9 cognition mechanisms into ARC or general temporal inquiry.

## Evidence handling experiment

Four new developer-authored binary table families, 24 pairs of observationally identical opposite-hidden-answer worlds, plus eight revealed controls. This repeats the causal design of Dot's independent audit using newly selected tables, not a blind generalization test. The host grants five of six direct points and optional parity in hidden trials. In revealed controls the necessary observation is granted. The exact binary contract admits two values under ambiguity; calibration is a host declaration.

| Readout | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| v9 conditional proposal, ambiguous (96) | 24 | 24 | 48 |
| v10 evidence-only, ambiguous (96) | 0 | 0 | 96 |
| v9 conditional proposal, revealed (16) | 4 | 0 | 12 |
| v10 evidence-only, revealed (16) | 16 | 0 | 0 |

The paired design guarantees a wrong answer in one world if an ambiguous bit is asserted, so these counts are not ordinary-world error rates. The new readout preserves a separate conditional prediction field. It is not a claim that withholding all novel predictions is intelligence. The important positive control is preserving directly established facts even if all generated explanations fail. Raw receipts, options and contrary witnesses were checked independently.

## Source-derived library and neural training

The ARC archive is the pinned upstream archive already shipped in v9 under `results/v7_external/reviewer/`; no new dataset download. Public training/evaluation split retained. A deterministic hash order selected 120/400 source training tasks and all 400 public evaluation tasks. Source acquisition uses only training demonstrations, with the last demonstration reserved for validation. Source test outputs are not consumed by the learner. The code selects only source-validated compositions and preserves source task ID, exact expanded syntax, validation index and evidence digest. All positive candidate outcomes plus a deterministic negative subsample train the MLP.

- 120 source episodes; 40,970 candidate attempts, 41,341 example executions, 82,850 expanded instruction executions, 10,932,550 input-cell visits, 111,952 mapping-cell visits.
- One macro admitted: `hflip → vflip`, source `6150a2bd`. It is composition of supplied operations, not an invented foundational operation. It did not occur in any fitting public target program in the macro arms.
- 1,994 neural training feature rows, 30 positive outcomes. 79,760 custom-engine training-row updates and 79,760 PyTorch training-row updates; another 79,760 rows for the custom-only parity control. 1,089 learned scalar parameters. Training on such imbalanced source data is a bounded experiment, not optimized guidance.
- Max custom/PyTorch parameter difference 1.1102230246251565e-16, max logit difference 1.7763568394002505e-15. The actual backend interchange works on Linux/Python 3.13.5, NumPy 2.3.5 and PyTorch 2.10.0+cpu. Cross-platform neural training was not run.

### Authored recurrence positive control

The learner acquired `crop0 → rot90` from four source demonstration pairs, using three for fitting and the fourth for precommitted validation. On five new test grids of the same recurring relation, primitive-only got 0/5, depth-two composition 5/5, depth-one plus recalled macro 5/5, and removal of that macro 0/5. This is a causal removal control for reuse within one authored task family, **not a causal chain of new capability acquisition**. Recalled search costs 19 target candidate attempts vs 307 for fresh depth-two composition. However, source acquisition costs 307 candidate attempts; total recalled candidate attempts 326 vs 307 fresh for this single target task. Source input-cell visits 25,478 plus target 1,146 = 26,624 vs 26,565 fresh. There is no full-cost superiority established by this positive control. It establishes executable reuse, not independent improvement of learning ability.

## Frozen public evaluation

All 400 evaluation tasks, 419 test grids per arm. One output per grid, exact task only if every grid is correct. Code and hand-selected grammar were developed with knowledge of public ARC, and a small 8-task smoke run preceded the final protocol; this is not blind evaluation. Primitive-only bank has 18 candidates, depth-two bank at least 307. All other arms use a maximum 128 attempted candidates/task. The learned and fixed composition arms use the same base bank; macro/sham arms expand it. Candidate count does not match exact instruction, feature, training, or CPU cost. A sham library has the same number and expanded lengths of programs, sampled without target knowledge; it is not guaranteed to be uninformative. A retained program could change the search order or crowd out a candidate, which is part of the test.

| Arm | Exact tasks /400 | Correct grids | Wrong | Withheld | Candidate attempts |
|---|---:|---:|---:|---:|---:|
| Primitive | 1 | 1 | 0 | 418 | 7,200 |
| Fixed composition | 1 | 1 | 0 | 418 | 51,200 |
| Geometry composition | 1 | 1 | 1 | 417 | 51,200 |
| Random composition | 1 | 1 | 1 | 417 | 51,200 |
| Source macro composition | 1 | 1 | 0 | 418 | 51,200 |
| Sham composition | 1 | 1 | 0 | 418 | 51,200 |
| Untrained neural | 0 | 0 | 1 | 418 | 51,200 |
| Trained neural composition | 1 | 1 | 1 | 417 | 51,200 |
| Trained neural + macros | 0 | 0 | 1 | 418 | 51,200 |

**Negative result:** the small direct grid language is weaker than the established v9 relational solver in the available matched sample. The trained ranker failed to beat fixed controls; adding the learned macro to it lost the one correct grid. No scientific evidence of a general learning advantage. All source costs are additional. The main campaign includes a 20-task bridge subset: native and combined both solve 2/20 (2 correct, 0 wrong, 21 withheld test grids), with 2,304 additional native attempts beyond the direct-composition arm. Do not compare 1/400 direct-solver score with Claude's separately reported whole relational benchmark as though they were identical solvers.

## Exploratory direct relational-prefix follow-up

After the above negative result, a separate 32-task public evaluation sample was selected by an outcome-independent hash tag. The original full campaign remains frozen. This follow-up is exploratory and already exposed, not a new blind test. The native solver receives cap 10,000; prefix arms can call native solver on identity and seven other prefixes, up to 2,000 attempts per call and 10,000 total per task. Actual work, not just the nominal cap, is recorded. Expanded prefix cost is added to the native minimum complexity; ties must agree. No target test labels enter the search. Trained ranker is reused as-is, without retuning to the evaluation set.

All eight arms solve exactly **1/32 tasks**, with one correct, zero wrong and 33 withheld grids. Native uses 32 calls / 4,830 relational candidate attempts. Fixed prefixes 256 calls / 36,879 attempts; geometry 256 / 30,226; random 236 / 29,714; untrained neural 241 / 31,729; trained 243 / 31,982; trained+macro 245 / 32,308; trained+sham 243 / 31,982. The learned macro was selected seven times by the trained+macro arm, but no extra task was solved. Extra transformed-grid work and neural source training are additional. This does **not** replicate Claude's exact 12-prefix experiment or establish that relational composition is universally ineffective. It shows this bounded protocol provides no improvement on this sample. We stop rather than optimize against these exposed results.

## Verification, replay, and limitations

`tools/verify_capability_v10.py` independently implements the grid transforms, object grouping, mapping, finite bank enumeration and fit/readout; re-enumerates all attempted candidates including rejected ones; verifies source lineage, training rows, custom-only numerical continuation, all score/work counters and authored controls; replays native bridge calls. Ranking functions are replayed, not independently rediscovered. `tools/verify_relational_v10.py` independently executes the prefixes and replays each native call. Both audits verify source/evaluation IDs from the archived corpus and compare prediction records with evaluator labels. `audit_evidence` independently checks exact receipt constraints and countermodels. These are independent code paths within the same research implementation environment, not a third-party scientific replication.

The main independent audit checked 120 source episodes, 40,970 source candidates, 3,600 target trajectories, 3,771 target forecasts, 416,800 target candidates, 20 native bridge replays and four authored recurrence arms. The relational-prefix audit checked 1,752 native calls and 272 forecasts. Source validation, target revalidation, candidate caps, primitive restrictions, contradictions, unknown mappings, resource limits, no promotion from incomplete source search, and neural parameter interchange are covered by focused unit tests.

Remaining limitations: one authored grid language; neural architecture and learning rule supplied; no independently learned new observations or interventions; no learned causal A→B→C chain; no reciprocal capability improvement; no independent unfamiliar family evaluation; no autonomous source-trust discovery; no verified full-compute superiority. Input-cell counters measure visits, not all arithmetic or object grouping work; ranking-row counts are not FLOPs; native relational feature construction and wall time are not fully equalized. The reported neural training-row counts are not FLOPs. Calibration assumptions remain. Public exposure precludes blind claims. No new GitHub CI matrix run or paid resources. No AGI claim.

## Reproduction

From repository root use the README commands. Evidence lives in `results/v10_m1/`; source archival data and original v9 provenance remain present. The exploratory smoke artifact generated before final control expansion is retained separately and is not the final protocol. The exact archived source and final protocol are checked by the independent verifiers. Older source distribution can be restored with `python tools/reconstruct_v9.py --out <new-directory>`.

Final local checks: the full combined suite passed **641/641 tests in one run** (618 inherited and 23 new). The new CPU CI smoke commands passed locally; a wheel built without network dependency resolution and the installed package passed version, executable-transform and neural-engine import probes. The full 120-source/400-target campaign regenerated byte-identically including the compressed bytes (SHA-256 `956071865063ed04d777f55b8b0ad17c06b5200a10fbd714ffaf0dd7a5d4f916`). The v9, v8, and v7 historical recovery checks passed; no hosted CI or complete inherited non-unit-test matrix run for v10 is claimed.

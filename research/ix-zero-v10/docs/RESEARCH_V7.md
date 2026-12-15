# v7 research record: adaptive cognition and evidence

## Baseline and methods

The supplied GitHub main archive is identified by its ZIP comment `bde09f127c24b1a4387563a9a7a385511b9fc847` and SHA-256 `5c9b008630c7069a311c3be2deeb48ac97d6686cbc4785e0f9d84ec189f7ce87`. Its 553 manifest entries verified before development. All 124 reviewer solver-source hashes matched it. The original research-only archive (29 internal entries verified), exact reviewer package, earlier world and door scripts and the historical evidence remain available. This version does not claim that all previous research goals are complete.

The native adaptive module extends structural execution with scan/history recurrence; search constructs candidate expressions compositionally, searches subsequence predicates and alternative temporal/factored representations, retains unpromoted alternatives, allocates a host-supplied search grant across methods, and ranks subsequent search using episode-local development evidence. Failed audits are recorded and require new development evidence before renewed promotion. Components may be promoted separately with a scope-bound audit. A host registry and signed receipts replace self-declared provenance in this path. Existing paths are retained, including their known limitations. A separate training-only grid controller tests solver choices using leave-one-out demonstrations, rejects strategies with errors or no correct validation result, and abstains on disagreement.

## Authored structural campaigns

Two predetermined seeds (731001 and 732001), four trials per family and 13 authored families each, eight development observations, eight disjoint audit observations, 24 disjoint test cases per trial. Test magnitudes and lengths extend development ranges. No test labels enter search. Both arms receive identical packets and a nominal grant of 160,000 candidate-input evaluations per case. The v6 arm is the unmodified structural learner, not a full system with all alternative learners. Both simulated observers derive their labels from the same host evaluator; this tests protocol behavior, not actual independent provenance. Candidate-input evaluations do not equal actual instructions or wall-clock compute.

| Arm | Primary correct/wrong/abstain | Confirmation correct/wrong/abstain | Total candidate-input evaluations |
|---|---:|---:|---:|
| v6 structural | 0 / 0 / 1248 | 0 / 0 / 1248 | 16,640,000 |
| v7 adaptive | 912 / 0 / 336 | 960 / 0 / 288 | 8,232,204 |

| Family | v7 correct / 192 | Wrong |
|---|---:|---:|
| nonzero | 192 | 0 |
| not_two | 192 | 0 |
| exclude_two_values | 192 | 0 |
| prefix_sum | 192 | 0 |
| prefix_product | 192 | 0 |
| prefix_max | 72 | 0 |
| count_positive | 192 | 0 |
| alternating_sum | 24 | 0 |
| lag_one | 192 | 0 |
| lag_two | 120 | 0 |
| conditional_selector | 120 | 0 |
| factor_sum_product | 192 | 0 |
| opaque_digest | 0 | 0 |

Supplementary v6 native flat learner control on the two scalar families: conditional_selector 120/192 and factor_sum_product 192/192, no wrong predictions, identical aggregate scores to v7. Do not attribute those gains against the structural arm to an invention absent throughout v6. The broad remaining sequence failures suggest limited expressive/search coverage; the digest control is a synthetic negative control, not a proof of irreducibility. Neither these experiments nor the unit tests establish autonomous grammar invention, AGI, or calibrated risk on arbitrary tasks. The prior v6 false-promotion comparison has not been rerun under matched conditions; no global reduction in wrong predictions is claimed.

## External ARC runs

Upstream ARC-AGI-1 commit `399030444e0ab0cc8b4e199870fb20b863846f34`. The upstream tarball, reviewer selection/output and checksums are unchanged. The original training run was independently re-executed locally with the exact v6 tree; all 150 solver-task rows matched except timing. The frozen evaluation split was then sampled using seed 729107, before v7 solver changes. The legacy public training sample excludes six documented tasks. Neither split proves absence of other exposure. The v7 fresh evaluation sample (30 tasks, seed 730072) excluded previous sampled IDs, including the aborted pre-freeze sample. The aborted launch produced no score. All final solver hashes matched the frozen record. No tuning against either fresh sample followed the results.

| Sample | Enumerator | Objects | Relational | Adaptive portfolio |
|---|---:|---:|---:|---:|
| v6 training, 50 tasks | 1 | 1 | 4 | not run |
| v6 evaluation, 50 tasks | 0 | 0 | 1 | not run |
| v7 evaluation, 30 tasks | 0 | 0 | 0 | 0 |

The training sample contains 52 test pairs; all wrong counts zero and union of six distinct solves, not operational 12% accuracy. The first evaluation sample contains 50 pairs: relational one correct, one wrong, 48 abstentions, all other arms abstain. The last sample contains 32 pairs; all four arms abstain, no errors. Aggregate candidate grants are 10,000 per individual solver and 30,000 for the portfolio; not equal compute. The new selector used 311,580 attempts and yielded no correct output. This is negative evidence: the conservative selector did not solve an external problem on this sample, and search vocabulary remains insufficient. No competitive improvement or official benchmark score is claimed. Stronger DreamCoder/PushGP-style comparisons remain unrun.

## Environment and regression investigations

The optional IX-Equilibrium adapter was executed against the separately supplied v0.1.0 archive. Its 156 tests passed. The host authored a virtual scalar plant and translation, while the learner generated a discriminating input of -2 and used measurements for new hypothesis search. The final unpromoted candidate predicted 7/7 separate values correctly. One trust root was insufficient for promotion and a denied host grant produced no adapter command. This is actual virtual execution, not physical actuation, independently verified truth or a native autonomous general-purpose tool interface. No donor source was merged or relicensed.

The original Unfamiliar World script again acquired three unfamiliar action mappings, 48/48 each, and achieved the planning goal. A hidden law change caused 47/48 wrong predictions before contradictory evidence, then 48 abstentions after withdrawal. Recovery under a host-assigned new action identifier was 48/48 with a further plan achieved. It did not independently discover the changed law or understand the open-ended English question. The original structured Door test again produced three reachable route results and an unreachable full-wall result; free English physical interpretation remains unsolved. Both are preserved regressions, not new improvements.

Live native HTTPS retrieval was attempted twice and blocked at DNS in this environment. No live web acquisition, authenticated browser/desktop session, terminal autonomy, native Julia/Ada collaboration or general software comprehension was established. These are unresolved research requirements, not optional substitutes for general cognition.

## Nine cognitive freedoms

| Objective | v7 status |
|---|---|
| Invent representations | Partial: candidate state/history and factor selection within authored forms. New grammar invention open. |
| Construct reasoning methods | Partial: executable composition and learned calls, not arbitrary method invention. |
| Modify search strategies | Partial: adaptive episode ordering and grid validation; external accuracy not improved. |
| Continue after failed verification | Native episode revision and retained hypotheses; fresh evidence required. Autonomous continuous investigation open. |
| Reuse across tasks without reset | Native checkpoint replay, learned calls and dependency withdrawal; long-horizon retention not established. |
| Self-extend mechanisms | Bounded compositional programs only. Architecture/grammar self-extension open. |
| Generate and validate counterfactual hypotheses | Generated discriminating inputs and alternative terms; open-ended causal counterfactuals open. |
| Maintain independent evidence ledger | Scoped authenticated receipts and replay; actual observer independence not proved. |
| Articulate abstention/promotion reasons | Machine-readable failure categories and resource requests; general causal self-understanding open. |

## Remaining requirements ledger

The original 30 goals are preserved below with explicit current status. The user-directed constructive hacker mindset is reflected in alternative representations, counterexample retention, search switching and generated probes. General creativity, unrestricted representation invention and self-improvement are not demonstrated. Independent evaluator integrity, authorization and resource boundaries remain necessary. Do not alter held-out evaluations to make a release pass.

| # | Goal | v7 status |
|---:|---|---|
| 1 | Autonomous representation invention | Bounded new structural candidates; general invention open. |
| 2 | Unified cognitive representation | Partial across adaptive structural methods; semantic unification open. |
| 3 | Autonomous mechanism selection | Native episode and grid controller; external generalization unproven. |
| 4 | Cross-mechanism problem solving | Partial compositional calls and strategy switching. |
| 5 | Generalized active inquiry | Native generated mutations and disagreement; broad inquiry open. |
| 6 | Autonomous problem decomposition | Bounded output factoring/recurrence; unfamiliar compound tasks open. |
| 7 | Advanced architectural self-model | Limited recorded search diagnostics; semantic model open. |
| 8 | Native source-code comprehension | Open. |
| 9 | Autonomous cognitive diagnosis | Partial failure categories, no general causal diagnosis. |
| 10 | Autonomous prerequisite discovery | Partial measured requests; general prerequisite discovery open. |
| 11 | Independent mechanism invention | Authored grammar composition; arbitrary mechanism invention open. |
| 12 | Architectural self-improvement | Open; no unrestricted architectural modification demonstrated. |
| 13 | Continuous cognitive development | Resumable episodes, but no sustained autonomous research loop. |
| 14 | General natural-language understanding | Open, controlled grammar retained. |
| 15 | Independent grammar acquisition | Prior bounded work retained; open generally. |
| 16 | Ontology/world-model construction | Open, supplied schema remains necessary. |
| 17 | Broad cross-domain transfer | Partial bounded learned calls; broad transfer open. |
| 18 | Causal adaptation | Revision and withdrawal; autonomous causal world discovery open. |
| 19 | Creative reframing | Bounded prior planning and alternative search; open-world reframing open. |
| 20 | Long-horizon planning and goal formation | Prior bounded planning retained, general independent goals open. |
| 21 | Lifelong developmental memory | Journal and dependency-aware reuse; deep sustained growth unproven. |
| 22 | Donor capability parity | Inventory retained; complete native parity/ablation open. |
| 23 | Native multi-architecture communication | Julia/Ada runtimes absent; open. |
| 24 | Complementary cognitive collaboration | Internal partial; separate virtual Equilibrium experiment only. |
| 25 | Autonomous Internet research | DNS blocked, live access not demonstrated. |
| 26 | General software/Windows comprehension | Open. |
| 27 | Autonomous tool construction | Bounded executable programs; general software construction open. |
| 28 | Epistemic reliability | Improved scoped audit in new path; legacy vulnerabilities and false root assignments remain. |
| 29 | External benchmarks and competing architectures | Frozen ARC runs completed, competitive baselines open. |
| 30 | Independent general-intelligence evaluation | Open; reviewer reproduction and authored tests not independent AGI evaluation. |

The most consequential missing prerequisite is still semantic grounding and world-model construction that can discover its own state and relevant abstractions outside the supplied schema. The external zero-solve portfolio result and unresolved sequence examples reinforce the need to investigate representational search rather than just increase the number of mechanisms. This is an experimental research candidate, not completion of the AGI roadmap.

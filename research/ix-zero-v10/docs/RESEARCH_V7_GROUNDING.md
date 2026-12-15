# v7.0 grounding integration: research record and remaining requirements

This is an update to the unpublished v7.0 candidate, not a new public version. The exact previous candidate archive hash and 652-entry manifest are preserved in `results/v7_grounding_baseline/`. All previous manifest entries remain byte-identical except five explicitly updated documentation, packaging and workflow files; their exact originals are also retained. The earlier [adaptive cognition record](RESEARCH_V7.md) remains unchanged, including the unfavorable ARC results and previously unresolved research objectives.

## Research question

Can the learner construct a meaningful predictive representation from unfamiliar action/observation streams before attempting a goal, without receiving the environment's state schema, hidden variables, object names or laws?

We implemented active predictive-class discovery, model-relative concept construction, composed behavioral predicates, active lexical inquiry, a separate scoped audit, native graph-based planning, contradiction monitoring and a bridge to the existing executable-program synthesizer. The premise is related to observation-table automata learning (Angluin, 1987, *Learning Regular Sets from Queries and Counterexamples*), predictive state representations (Littman, Sutton and Singh, 2001, *Predictive Representations of State*) and the symbol grounding problem (Harnad, 1990). These are research antecedents, not comparisons run here. The finite deterministic hypothesis class and experimental interface are authored inductive biases. Behavioral predicates are grounded in measured/predicted consequences, not a claim of unrestricted conceptual or architectural invention.

## Frozen primary and confirmation experiments

The initial integration was frozen before the scored primary/confirmation runs. `results/v7_grounding/frozen-protocol.json` records exact solver/evaluator source hashes and seeds 781100, 782100. Each campaign contains four seeds for each of four authored families (16 worlds): randomly connected aliased machines, hidden latches with compound sensor readings, spatial navigation with an isolated impassable cell on a direct route, and physically distinct but behaviorally equivalent states. Each family/seed pair is distinct; some numeric seeds overlap across different families due to the family offset. The learner is separately instantiated for each world, not trained on the preceding world's hidden data. The later refinement campaign uses entirely separate numeric seeds.

Each world grants up to 4,000 measurement calls, 100,000 experimental actions, 2,000,000 counted search-work operations, and a 28-action development horizon. The learner generates its own measurement queries and receives no hidden-state labels. Twelve 30–33-action audit traces are disjoint from development histories. Each of 100 held-out trajectories has 36–42 actions, exceeding the development horizon. A trajectory is correct only if every observation (including reset) matches. An unpromoted model abstains. The two signed fixture sources use the same evaluator and are not independent. Five fixed-history majority controls (depth 0, 1, 2, 4, 8 with shorter-history fallback) receive the identical actual development traces and no audit/test labels. These controls are not the entire v6 or pre-grounding v7 system, and they do not establish an advantage over state-of-the-art active automata learners.

| Arm | Primary correct / wrong / abstain | Confirmation correct / wrong / abstain | Total correct / 3200 |
|---|---:|---:|---:|
| Current observation (history 0) | 400 / 1200 / 0 | 400 / 1200 / 0 | 800 |
| History 1 | 429 / 1171 / 0 | 455 / 1145 / 0 | 884 |
| History 2 | 580 / 1020 / 0 | 591 / 1009 / 0 | 1171 |
| History 4 | 674 / 926 / 0 | 661 / 939 / 0 | 1335 |
| History 8 | 676 / 924 / 0 | 661 / 939 / 0 | 1337 |
| Active predictive grounding (prefix strategy) | 1400 / 0 / 200 | 1500 / 0 / 100 | 2900 |

29/32 audited models are behaviorally equivalent to their evaluator's reachable finite worlds and have the same minimal number of distinguishable classes. This was checked separately by product-graph equivalence and partition refinement, using hidden truth unavailable to the learner. The remaining three spatial worlds exhausted the experiment horizon; all 300 corresponding held-out predictions abstained. No incorrect trajectory was produced by the promoted models in these experiments. This does not establish a zero-error rate generally. In the aliased family six physical states reduce to three predictive classes; we do not claim recovery of every inaccessible physical state.

### Grounded concepts, active words and planning

The evaluator fixes an opaque word target before model learning (a future behavioral consequence or spatial beacon). In the 29 promoted worlds, the lexical learner receives one positive and one negative initial demonstration. It composes candidate future tests from the learned graph and requests up to eight additional labels by disagreement; in total it requested 70 additional labels (128 demonstrations across the 29 worlds). Independent-of-development, but same-fixture, signed audits precede held-out classification. All 1,856/1,856 held-out Boolean lexical predictions were correct, and all 29 planned actions sequences achieved the specified goal in the actual synthetic environment, each matching the evaluator's shortest path. Five of these plans navigated a spatial world with an obstacle on the direct route. The three unpromoted worlds did not enter lexical/planning evaluation. These are single-word extensional predicates supplied through host labels, not comprehension of free English, syntax, or discovery of physical object ontologies. The prior standing-door English problem is still open; this spatial result is a bounded behavioral bridge, not a pass of that ordinary-language challenge.

### Revision, evidence and cross-mechanism use

Both campaigns include a conflicting-reset negative control (detected and blocked) and a deliberately tiny measurement grant (stopped, then successfully resumed). Each also includes one hidden law change: swapping action effects caused a fresh monitoring discrepancy and withdrawal. Relearning the changed world with previous distinguishing suffixes versus a cold start yielded equivalent promoted models in both cases. Warm/cold counts were 164/350 and 109/125 queries, 1562/3651 and 816/940 actions. Two cases are insufficient to establish broad transfer or guaranteed efficiency improvement. Prior knowledge was not retained as truth after the change. A separate compression probe per campaign sent the discovered transition table to the existing native adaptive synthesizer; each returned 20 candidate terms, explicitly unpromoted because the inputs were model-derived. No true source independence was established.

## Refinement after the development horizon failure

The initial learner added every prefix of a counterexample, sometimes unnecessarily extending future measurement length. We preserved both frozen initial campaigns, added a native alternative that localizes counterexamples and composes distinguishing suffixes from learned state representatives, and froze a new comparison. `refinement-protocol.json` pins the unchanged original learner plus the new refinement mechanism and evaluator. Seed 801100 with offsets of 10,000 yields 20 fresh worlds (four random, four latch, eight spatial, four aliased), no repeated family/seed pair. The two arms receive identical host grants, action interfaces, audit inputs and held-out test inputs. They choose their own different development queries; their actual computation and observations are measured rather than assumed equal. No held-out labels select the model or refinement.

| Metric | Original prefix refinement | Localized adaptive refinement |
|---|---:|---:|
| Equivalent audited world models | 19/20 | 20/20 |
| Held-out exact trajectories | 1900/2000 | 2000/2000 |
| Wrong trajectories | 0 | 0 |
| Abstentions | 100 | 0 |
| Measurement calls | 7988 | 5064 |
| Executed development actions | 84453 | 43043 |
| Counted search-work operations | 65955 | 36579 |

The new arm performed 40 localized refinements with no prefix fallback in this particular run. It used about 49.0% fewer experimental actions and 36.6% fewer measurement calls overall, but was more costly in one random world. One original spatial episode stopped on the horizon grant; all eight refined spatial worlds completed. Both algorithms remain available. This is a targeted, authored, equal-grant comparison, not a proof of general reasoning or equal CPU usage. The apparent gain is measured on the new sample only. We do not overwrite the three failures from the earlier campaigns or report a pooled best-of-arms score.

## Reproducibility and evidence

The complete raw reports include generated experiments, actual observations, frozen candidates, scoped receipts, expected outcomes, predictions, abstentions, costs and negative controls. The frozen protocol records source hashes before each scored run. The read-only verifier re-executes all three campaigns and compares the complete canonical JSON records; it has no benchmark-accuracy threshold. It checks 52 unique family/seed worlds, 23,200 trajectory-arm predictions (3,200 trajectories across six arms and 2,000 across two arms, including repeated cases across controls) and 1,856 lexical predictions. These are not 25,056 independent AGI tasks. Revision/negative controls and preliminary pilots are separate. The preliminary feasibility script and raw pilot outputs are retained for transparency; early development pilots used evolving code, not the frozen protocol, and are not counted in the scored confirmation. The exact previous candidate is reconstructable for frozen ARC reproduction; adding a Python module changes the source-inventory fingerprint even though the previous ARC solver files are unchanged.

No fresh ARC score is claimed by this integration. The existing v7 external ARC results (including the 0/30 portfolio) remain as recorded. No native DreamCoder/PushGP or general language-model comparison, genuine independent audit, live Internet, authenticated browser/desktop, native Julia/Ada donor collaboration, or new IX-Equilibrium grounding integration was performed. The earlier IX-Equilibrium probe remains preserved, not a full donor merger. The new grounding callback is a candidate bridge to authorized experimental environments, not a proven general adapter.

## Nine cognitive freedoms: current integration status

The new path does not displace earlier mechanisms. It supports alternative hypotheses, counterexample localization, generated experiments, composed concepts and explicit resource escalation requests under a host grant. This preserves constructive skeptical inquiry rather than treating the first solution as correct. Intellectual flexibility is not equivalent to permission to edit an evaluator, forge evidence or grant itself external permissions. The following status supersedes only the corresponding status descriptions for the grounding extension; earlier evidence remains intact.

| Objective | Current status |
|---|---|
| Invent representations | Predictive-state classes and composed behavioral predicates inferred without hidden schema; unrestricted concept/ontology/grammar invention remains open. |
| Construct reasoning methods | Model-based planning and cross-mechanism program proposals; arbitrary reasoning-method invention open. |
| Modify search strategies and resources | Two retained refinement paths; refined mechanism chooses localization/fallback; resource stop/resume. General self-designed search policies and independent resource negotiation open. |
| Continue after failed verification retaining discoveries | Resumable observations, contradiction rejection, behavior-level no-audit-shopping, change withdrawal/relearning. General autonomous ongoing investigation open. |
| Reuse discoveries across tasks without reset | Earlier adaptive memory retained; two warm-restart experiments reuse test suffixes as proposals, no broad cross-world knowledge transfer or trusted grounding checkpoint reload. |
| Self-extend cognitive mechanisms | New behavioral predicates and existing native program synthesis; arbitrary grammar/architecture modification and independently validated self-improvement open. |
| Generate and validate counterfactual hypotheses | Observable consequences of alternative action sequences, active tests and new discriminating questions; general causal counterfactuals in stochastic/open worlds open. |
| Maintain independent evidence ledger | Frozen scopes and disjoint registered roots; actual independence, security isolation and collusion resistance remain unresolved. |
| Articulate reasons for promotion/abstention | Structured statuses (measurement conflict, horizon/measurement/work exhaustion, rejected model, unresolved meaning), not general semantic introspection. |

## Remaining 30-objective research ledger

The original objectives in the previous v7 research record are retained in order. The following is the current scope, not a claim that AGI or the roadmap is complete.

| # | Objective | Status after grounding integration |
|---:|---|---|
| 1 | Autonomous representation invention | Partial: behavioral states and composed predicates; discover arbitrary object/relational/continuous representations and invent new hypothesis classes. |
| 2 | Unified cognitive representation | Partial: learned graph can feed native structural synthesis; unify meaning, state, language, plans, knowledge and evidence across all engines. |
| 3 | Autonomous mechanism selection | Partial: native strategy selection and localized/fallback refinement; general cross-family and external benchmark selection unproved. |
| 4 | Cross-mechanism problem solving | Partial: derived transition programs and prior learned calls; autonomous multi-engine composition under novel tasks open. |
| 5 | Generalized active inquiry | Improved bounded environment/lexical query generation; open-ended inquiry and unknown action discovery open. |
| 6 | Autonomous problem decomposition | Partial: behavior distinctions, prior output factoring and recurrence; unfamiliar compound task decomposition open. |
| 7 | Advanced architectural self-model | Limited search diagnostics; executable conceptual self-understanding and mechanism introspection open. |
| 8 | Native source-code comprehension | Open. |
| 9 | Autonomous cognitive diagnosis | Improved localization and explicit resource/conflict reasons; general causal diagnosis open. |
| 10 | Autonomous prerequisite discovery | Partial: distinguishes missing state/experiment evidence and budget stops; general prerequisite discovery open. |
| 11 | Independent mechanism invention | Authored finite model and grammar; arbitrary reasoning procedure invention open. |
| 12 | Architectural self-improvement | Open: no independent general architecture design and self-modification demonstrated. |
| 13 | Continuous cognitive development | Resumable episodes and revision; sustained autonomous developmental research loop open. |
| 14 | General natural-language understanding | Single opaque lexical predicates only; ordinary language understanding and physical-language grounding open. |
| 15 | Independent grammar acquisition | Prior limited work retained; compositional syntax, semantics and unfamiliar language grammar open. |
| 16 | Ontology/world-model construction | Partial: finite predictive behavior model without supplied state schema; real objects, spatial coordinates, relational ontologies, hidden continuous/stochastic state, nonresettable worlds and hypothesis-class discovery open. |
| 17 | Broad cross-domain transfer | Limited warm suffix reuse and prior learned calls; invariant concept transfer between heterogeneous worlds open. |
| 18 | Causal adaptation | Detect/withdraw/relearn after fresh changed-world measurement; general interventions, causal identification and change discovery without reset open. |
| 19 | Creative reframing | Localized experiments and prior structured planning; general semantic reframing and creative alternatives open. |
| 20 | Long-horizon planning and goal formation | Finite learned graph planning toward host-provided behavioral goals; open-world planning and autonomous objective formation open. |
| 21 | Lifelong developmental memory | Earlier adaptive checkpoints plus grounding episode/ledger and suffix reuse; persistent trusted grounding knowledge, long chains and scalable dependency management open. |
| 22 | Donor capability parity | Inventory retained; full native parity and independent ablations open. |
| 23 | Native multi-architecture communication | Julia/Ada donor execution and integration open. |
| 24 | Complementary cognitive collaboration | Limited native graph-to-program synthesis and prior Equilibrium probe; autonomous donor collaboration and grounding-to-Equilibrium environment adapter open. |
| 25 | Autonomous Internet research | Earlier live DNS attempt blocked; independent live search/browser/document/desktop/terminal research and authorized sessions open. |
| 26 | General software/Windows comprehension | Open. |
| 27 | Autonomous tool construction | Bounded executable programs and experiment composition; general software/tool construction open. |
| 28 | Epistemic reliability | Improved scoped grounding audits, drift withdrawal, no audit shopping; stochastic uncertainty, false root assignments, legacy correlated corruption and matched false-promotion regressions remain open. |
| 29 | External benchmarks and competing architectures | Previous ARC frozen results preserved; fresh external grounding benchmark, competitive ARC, matched DreamCoder/PushGP-style and stronger active-model baselines open. |
| 30 | Independent general-intelligence evaluation | Open; synthetic evaluator truth and local reproduction are not independent AGI evaluation. |

## Next missing prerequisite

The next research barrier is moving from a known finite-state hypothesis class toward discovering **which representation class** is appropriate. A transition graph can model observable behavior without a named schema, but it may grow combinatorially, cannot infer arbitrary causality or object identity, and assumes reset/determinism. Investigate alternative compressed factored, relational, continuous and probabilistic models; use observed predictive failure and actual resource costs to select, construct, combine and revise candidate classes. Validate separately on unfamiliar, nonresettable and noisy environments with genuinely independent evidence. Connect learned invariants to compositional language and open-ended tasks, rather than hardcoding answers to the door test or treating more candidate search as general understanding. No general AGI claim is made.

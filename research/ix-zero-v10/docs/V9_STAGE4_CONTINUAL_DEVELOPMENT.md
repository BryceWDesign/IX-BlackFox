# Stage 4: continual intellectual development

Internal cumulative handoff, version **9.0.0**. The existing native runtime and previous research APIs remain unchanged. The new code is synchronous, data-only, finite, opt-in and standard-library-only. No network, executable propagation, external inference, self-modification, biological simulation, or increased host permissions are introduced. This is a bounded engineering milestone, not achieved AGI or validated independent cognitive development.

## Functional mechanisms

`ix_zero.continual_v9.EpisodicStore` extends the existing v9 `CognitiveInquiry` reference and snapshot interfaces:

- Consolidate only an inquiry that can be replayed and produces an audited reference. Keep the full finite model catalog, live alternatives, refutations, scope, source declarations, receipts, and freeze/reopen events. Content-addressed blobs are deduplicated and losslessly folded. The local archive is bounded to 32 events and 16 MB of folded blobs. Recalling a record reconstructs its actual state and retains its stale status; recall is not authorization. Export and restore verify all episode identities and reconstruct the event ledger under caller-supplied source policies. Valid alternate compression streams restore without requiring the same encoder output. Hashes do not authenticate real-world observers or trusted clocks.
- Retrieve proposals by compatibility with actual new calibrated target evidence. Rebuild a candidate catalog with those terms as additional hypotheses; no old label becomes new evidence. A reference need not be correct outside its original scope. The host supplies the context/epoch names and calibrated source inventory. Retrieval selection and its limits are authored, not learned automatically.
- Derive conservative lineage from actual prior reference inputs carried by an audited descendant inquiry. A target contradiction rejects the proposal only in that target. A later contradictory calibrated observation in the same host context quarantines the affected old finite-scope memory and all its descendants, not unrelated memories. Old evidence is retained in full. A contradiction is not proof of change rather than sensor noise; a new episode requires a fresh audit. No automatic revival of stale data or execution beyond the host.
- `freeze_experience` and `complete_experience` preserve a pre-measurement bank and replay-verify the actual receipt extension. Every offered source probe must be measured once in order on a static task. The learner measures reduction in distinct finite behavioral alternatives relative to the frozen initial bank. Denials, altered context, forged frozen features and incomplete source trials are rejected. `learn_method` constructs bounded scoring expressions from four authored observable features (pair separation, worst-case reduction, outcome diversity and novelty), with addition, subtraction, minimum, maximum and scaled multiplication. It minimizes source selection regret, with a size tie-break. The generated formula is inert structured data interpreted by a bounded evaluator, not source code or a discovered fundamental primitive. Training, source observations, replay and selection have explicit finite grants. The formula is evaluated on wholly held-out named scalar laws; the source protocol does not read target labels. This is bounded method synthesis, not a mechanism that autonomously invents new learning languages.

## Neuroscience and substrate-independent motivation

The engineering decisions below translate selected cognitive functions into digital affordances. They do **not** simulate the nervous system, imply biological equivalence, or validate subjective awareness.

| Verified reference | Computational hypothesis implemented/tested | Boundary |
|---|---|---|
| Zhang, Fell & Axmacher (2018), *Electrophysiological mechanisms of human memory consolidation*, [DOI](https://doi.org/10.1038/s41467-018-06553-y), [abstract](https://pubmed.ncbi.nlm.nih.gov/30291240/) | Separate acquisition from later replay and consolidation; keep episode provenance. | Human intracranial recording evidence links replay with memory; lossless digital replay is an engineered analogy, not the neural phenomenon. |
| Girardeau et al. (2009), *Selective suppression of hippocampal ripples impairs spatial memory*, [abstract](https://pubmed.ncbi.nlm.nih.gov/19749750/) | Compare a retained, replayed episode with fresh search and no recall. | Rat spatial-memory results do not establish benefits for arbitrary digital tasks. |
| van der Meer & Bendor (2025), *Awake replay: off the clock but on the job*, [review](https://pubmed.ncbi.nlm.nih.gov/40121166/) | Evaluate later reuse rather than presuming that more replay directly improves every online decision. | Review notes limited evidence for immediate online decision benefits. |
| Clayton & Dickinson (1998), *Episodic-like memory during cache recovery by scrub jays*, [abstract](https://pubmed.ncbi.nlm.nih.gov/9751053/) | Preserve event content, context and sequence instead of a naked remembered answer; test interference and updated evidence. | Host-provided context labels and receipt order are not self-discovered place/time representations. |
| Sumbre et al. (2001), *Control of octopus arm extension by a peripheral motor program*, [abstract](https://pubmed.ncbi.nlm.nih.gov/11546877/) | Functional inspiration for local computational specialization (Stage 3) and local dependency invalidation (Stage 4). | Not a model of the octopus nervous system. |
| Meta [Universal Brain Model](https://facebookresearch.github.io/neuroai/stable/neuralbench/models/universal_brain.html), [NeuralFetch](https://facebookresearch.github.io/neuroai/neuralfetch/index.html), [NeuralBench](https://facebookresearch.github.io/neuroai/neuralbench/index.html) and [benchmark protocol](https://facebookresearch.github.io/neuroai/stable/neuralbench/benchmark.html) | Distinguish input modality and target function; preserve task-family boundaries and shortcut controls rather than treat the benchmark as evidence of general intelligence. | NeuralBench evaluates brain-signal decoding models, not AGI. No neural recordings, weights, pretrained inference or benchmark scores were imported; raw neuroscience analyses and independent paradigm reproduction remain unperformed. |

These references were checked through their abstracts or official documentation, not a full systematic review or analysis of the original recordings. The same applies to the broader cross-species research roadmap, which remains open. Digital snapshots, reversible compression, deterministic replay, and bounded dependency traversal exploit computational affordances without asserting biological implementation.

## Matched experiments (eight seeded variants)

### Memory transfer and interference

One audited distinct-count source episode yields an actual `length(unique(arg))` reference. Each target has ten development observations, two subsequent observations (frozen audit only if predictions already agree), and two withheld requests. A single frozen source library is reused across all targets; derived lineage is retained after the comparison. Two task laws (distinct count and length), eight symbol relabelings per law, three arms. The shallow recall arm adds the reference and replays the target's warm receipts; the work metric includes the initial shallow setup, compatibility checks, and new catalog. The wide fresh control generates a larger language and more rival terms; this is **not** equal-capacity or matched actual compute. Correctness is within these known finite scopes and host calibration assumptions.

| Target law | Arm | Correct | Wrong | Withheld | Counted target work |
|---|---|---:|---:|---:|---:|
| Distinct count | Cold shallow | 0 | 0 | 16 | 161,450 |
| Distinct count | Recall shallow | 16 | 0 | 0 | 323,220 |
| Distinct count | Fresh wide | 16 | 0 | 0 | 1,203,523 |
| Length | Cold shallow | 16 | 0 | 0 | 165,732 |
| Length | Recall shallow | 16 | 0 | 0 | 329,648 |
| Length | Fresh wide | 16 | 0 | 0 | 1,211,630 |

Recall uses 73.14% fewer counted target units than fresh wide on the recurring distinct-count family, with no accuracy advantage. It costs more than cold shallow on the simple length family. The source alone costs 12 observed labels and 150,299 counted units. Consolidation/review/recall replay costs 361,224 additional counted units in the demonstration; portable restoration separately costs 421,858 replay units. These include auxiliary memories and tests of change, not just target search. No claim about general amortized CPU-time improvement; compression, hashing, serialization and Python bookkeeping are not fully metered. All targets are authored relabelings of recurring laws, not independent cross-domain learning.

Interference control: on four unique-only examples, the recalled distinct-count and length rules both fit. A repeated-symbol request remains disputed (34 viable syntactic terms). Two actual repeated-symbol observations refute the mismatching explanation and allow the later conditional value 3 (33 viable terms); the source episode is not globally erased. A separate contradictory reading in the original context quarantines the source and its one derived memory. An unrelated memory remains live. This proves local bookkeeping and conditional inference under declared assumptions, not independently learned context identity, drift diagnosis or source trust.

Four archived inquiry snapshots total 2,049,446 raw bytes and 823,490 internally folded bytes (59.82% smaller). The actual portable archive including metadata and hexadecimal encoding is 1,648,676 bytes (19.56% smaller than raw snapshots alone). Restored old evidence and rival sets remain recoverable. A memory index is not a neural consolidation mechanism or proof of reduced runtime memory pressure.

### Acquired investigation method

Five scalar source law families, eight seeds per family, nine actual observations per source episode. Each of six folds excludes the entire named target family; the outside-language family has no source examples. The source law identity is used by the experimental splitter only. All source tasks are static, scalar and use the same authored representation language. Candidate expressions are generated without target labels. Each target run has one initial and two additional authorized observations, then three distinct withheld requests. Total: 48 targets per policy, 144 forecasts each. Policies receive the same initial scope and physical grant; realized counted compute differs. Random, fixed separation, worst-case and novelty controls are retained.

| Policy | Correct | Wrong | Withheld | Counted target work |
|---|---:|---:|---:|---:|
| Random | 104 | 0 | 40 | 118,230 |
| Fixed separation | 120 | 0 | 24 | 123,850 |
| Fixed worst-case reduction | 120 | 0 | 24 | 123,956 |
| Fixed novelty | 109 | 0 | 35 | 124,244 |
| Acquired scoring expression | 120 | 0 | 24 | 125,764 |

Five of six folds construct composite scoring expressions; e.g. `min(add(outcome_diversity, novelty), separation)` or `max(sub(separation, novelty), outcome_diversity)`. One selects the single diversity feature. The 1,504 candidate scoring forms include syntactic variants; no new operator semantics are acquired. The learned method ties the strongest fixed methods and consumes more target work, plus 360 unique source measurements, source fitting/feature checks (113,764 counted units across unique source episodes), source replay (196,772 counted units), and 11,814,400 scoring-node evaluations across the six training folds. Those logical counters are not interchangeable wall-time units. All outside-language target requests are withheld; this does not establish arbitrary out-of-distribution safety. The negative result blocks a claim of an improved general learning mechanism.

## Reproduction and verification

```sh
python -m unittest discover -s tests -p test_continual_v9.py -v
python -m ix_zero.continual_v9_experiment --trials 8 --check --out .ixzero-stage4.json
python tools/verify_continual_v9.py .ixzero-stage4.json --replay
python tools/verify_continual_v9.py results/v9_stage4/campaign.json.gz --replay
python tools/verify_stage3_parent.py
python tools/verify_stage2_parent.py
python tools/verify_stage1_parent.py
python tools/reconstruct_v8.py --verify
python tools/verify_release.py
```

The separate verifier independently enumerates the experiment's finite term language and evaluates it with a separate interpreter, recomputes source bank gains, target probe choices, training-fold regret, 720 target forecast records and 96 memory forecast records, verifies receipt chains and permissions, and reconstructs the stored catalog/refutation inventory and lineage propagation. It checks 40 source episodes, 240 target trajectories, 48 memory trajectories, 480 target decisions, 1,080 source/target receipts and 619 memory receipts including archived/auxiliary repetitions (not independent events). Exact replay checks the complete training search and recorded costs; this is not a separate certification of every counted Python operation. Source-truth laws and catalog specification are shared protocol definitions, not independent test authorship. The previous 580 regressions and 21 focused tests passed separately; all earlier parent checks passed. See executed logs in `results/v9_stage4/`. A preliminary protocol is preserved; final accounting includes both frozen-feature passes and archive restore preserves verified compression bytes. Hosted CI and Stage 5 unified validation are not yet executed.

## Remaining blockers

No general autonomous memory selection, independent sensor calibration, learned context discovery, unrestricted conceptual invention, or general cross-domain method improvement has been demonstrated. Neurophysiological datasets and independent neuroscientific paradigms have not been analyzed. Stage 4 integrates with the existing v9 reference/snapshot API; unified operation of Stages 1–4, adversarial cross-stage validation and final GitHub workflow certification remain Stage 5 work. Retain all negative findings. No claim of AGI.

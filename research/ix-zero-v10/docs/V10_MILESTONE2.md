# IX-Zero v10.0.0 milestone 2: executable instruments of inquiry

**Objective: Zero can become the developer of its own intelligence.** This is the second internal engineering handoff, not a release or AGI claim. No version increment. The scientific question is whether a learner can acquire an executable procedure that makes a hidden distinction accessible under a finite observation budget, rather than merely retain an answer or fit a static explanation. The stronger CCCF claim that an acquired tool causes acquisition of a different tool is reserved for milestone 3.

## Implementation and interfaces

`ix_zero.instrument_v10` uses the v10 canonical data digest and an immutable, closed instruction language: `probe(action, zero_branch, one_branch)` and `emit(0 | 1 | None)`. The execution path is bounded memory of raw intervention and observation history. The learner synthesizes the topology, probe order, conditional branches and terminal decisions; it receives no finished measurement procedure, semantic action names, diagnostic class labels or evaluator truth. An evaluator may supply a separate reference reading at the end of a calibration episode; it is not accessible in the target procedure. No arbitrary code execution, inferred permissions, network action, self-replication or hidden-state access is added. All host actions are synchronous and explicitly granted. Denials consume an attempt and stop execution without guessing a reading.

The API accepts at most four named actions, three sequential observations and 128 matched-start cohorts. The experimental depth is two, with a depth-three three-bit parity unit test demonstrating composition beyond the experimental depth. In each calibration cohort, actual open-loop action sequences are separately executed on matched initialized episodes. `Corpus` rejects missing or duplicate schedules, conflicting cloned prefixes, conflicting reference readings, denied observations, duplicate receipt IDs and altered chains. This is a **host-declared deterministic clone contract**, not a claim that the learner can gather counterfactual evidence in arbitrary stochastic or nonrepeatable environments. A target episode may be stateful, cannot reset itself, and receives no calibration reference. Source and validation episode IDs must be disjoint; distinct IDs and digests are integrity checks, not independent proof of authenticity or physical calibration.

`learn` searches finite decision trees. Its lexicographic objective is maximize source correct coverage with zero source errors, minimize actual source policy interventions, then minimize syntax nodes and break ties by stable syntax order. An empty or conflicting terminal leaf emits no answer. `seal` validates the selected procedure on actual new source episodes, requiring no wrong answers, at least one correct answer, no missing reference and a complete executed trace. It never changes the source-selected program to fit validation. `restore_tool` validates JSON data and digest, and `use` runs it only under the same action scope; every campaign tool was actually serialized and restored before use. All inferred outputs are conditional proposals, not established facts, even if source validation succeeds. `replay` consumes actual logged observations without interventions and gives the same result; it rejects a missing required action instead of fabricating evidence. The raw receipts distinguish actions and reference observations. No predicted value is inserted as a raw observation.

The previously verified NumPy, custom neural engine and PyTorch integration remains unchanged. M2 acquisition uses exact symbolic tree synthesis to isolate the intervention hypothesis; it does not introduce a new trained neural mechanism or demonstrate a neural advantage. The grid solver and evidence-first adapter remain available without modifying their behavior. This new module is an opt-in instrument interface for later causal tests, not a replacement for all inherited inference.

## Frozen campaign

`ix_zero.instrument_v10_experiment`: eight seeds (61001–61008); six authored deterministic world families; two calibration regimes; five arms; five target profiles; eight target initial states per profile/arm/corpus. Opaque action identifiers are randomized by seed. Each world has three action ports and three binary initial factors; one is the desired hidden value. The learner sees action/reading sequences and the reference reading only during source acquisition or validation. The gate world makes the choice of the second intervention depend on the first reading; the unlock world changes state in response to an action and requires an ordered history; the parity world combines two observations; the direct world has a one-probe solution; the blind world is observationally indistinguishable under all allowed action sequences; the biased-reference world shares gate dynamics but supplies the opposite label during calibration. These are evaluator-authored examples, not a forced acquisition chain or independent worlds. The complete regime exhausts eight initial states; the sparse regime uses six source states with two disjoint states for validation, then tests all eight in fresh episodes. **Neither is a blind held-out family test.** The sparse split exposes sensitivity to incomplete support, not a generalization claim about unseen states after validation.

Controls:

- Adaptive: exact search over all finite branch-dependent action trees.
- Fixed: all nine length-two fixed schedules, with the same source-derived conditional terminal decoder and early stopping; no fixed schedule is deliberately weakened.
- Random schedule: preselected length-two schedule, same optimized decoder and early stopping.
- One probe: strongest one-action policy with learned decoder, using the same calibration corpus.
- Memory only: no action, source terminal prior; all tested source corpora contain both labels. This is a no-new-evidence control, not a strong general memory architecture.

All have the same calibration corpus and two-action target cap (one-probe and passive controls intentionally restricted), validation gate, and host permissions. Each arm is charged the complete calibration collection independently in its work ledger, though shared traces are stored once. The one-probe/memory arms receive more calibration than they need; no full-cost superiority claim is drawn against them. Counters include reference and action receipts, denied attempts, search nodes, alternative choices, prefix reads and label reads, and validation. Hashing, corpus construction, I/O, interpreter overhead and CPU time are not fully metered or matched. A same-trace replay tests evidence mediation/readout equivalence, **not** whether A was necessary for acquisition of B. The full replay is deterministic verification, not a new scientific sample.

Target profiles: native, permuted ports (without translation), shifted dynamics/reading, blind dynamics, denied port 0. The source tool is frozen across all profiles. Evaluator scoring is against the original hidden value, not the source reference, so biased calibration is visible. Target inference has no access to the hidden label or profile ID. Changed semantics are intentionally unannounced; the learner has no independent online calibration reference or adaptation mechanism. This isolates failure rather than claiming autonomous drift recovery.

### Main results: native, correctly calibrated families plus blind control

Each cell below has 320 outcomes (64 per family; biased-reference family excluded here and shown separately). C/W/A are correct/wrong/withheld. Actual native action attempts are also reported.

| Arm | Complete C/W/A | Complete attempts | Sparse C/W/A | Sparse attempts |
|---|---:|---:|---:|---:|
| Adaptive | 256/0/64 | 448 | 208/0/112 | 352 |
| Fixed | 224/0/96 | 416 | 176/0/144 | 288 |
| Random schedule | 100/0/220 | 200 | 72/0/248 | 112 |
| One probe | 64/0/256 | 64 | 64/0/256 | 64 |
| Memory only | 0/0/320 | 0 | 0/0/320 | 0 |

The complete gate-world adaptive procedure acquired the actual conditional probe rule from raw traces: observe the gate, then choose the appropriate second port and report its reading. Across eight seeds it recovered 64/64, while the optimal fixed schedule recovered 32/64 and withheld 32 (128 vs 96 actual attempts; both have a two-attempt cap). In the native unlock, parity and direct worlds, adaptive and fixed each recovered 64/64; a one-probe tool tied both on the direct world. In the source-blind family, all arms withheld 64/64; the independent verifier checks 48 nuisance-pair/action-word combinations, finding identical readings for opposite hidden values under every permitted action sequence. These are deterministic replicates with opaque names and initial-order changes, not 64 independent world families. No statistical significance claim is made.

Sparse calibration: gate adaptive 32/64 vs fixed 0/64; validation rejected the other adaptive gates and all fixed gates. Adaptive/fixed each recovered 56/64 in unlock and parity. Admission is deliberately conservative; source fitting alone does not suffice. The sparse setting has less source evidence but fewer confirmed tools. This is a bounded empirical advantage at a common observation cap, not identical actual work, and not evidence of universal intellectual efficiency.

### Negative controls: adaptive, complete calibration, all six families

| Profile | Correct | Wrong | Withheld | Actual attempts | Denied attempts |
|---|---:|---:|---:|---:|---:|
| Native | 256 | 64 | 64 | 576 | 0 |
| Permuted | 192 | 128 | 64 | 576 | 0 |
| Shifted | 96 | 224 | 64 | 576 | 0 |
| Blind replacement | 160 | 160 | 64 | 576 | 0 |
| Denied | 0 | 0 | 384 | 336 | 320 |

The 64 native errors are all from the deliberately false calibration reference. The learned tool was validated against the wrong reference and transferred that error to target output. A fresh reference is not proof of reliability. Under blind replacement, old learned tools still issue wrong proposals; source-blind detection does not imply recognition of a formerly useful instrument becoming blind. These are substantial unresolved weaknesses. Every conditional output retains its evidentiary status. Denied profiles result in no issued answers. In the sparse regime, native adaptive 208 correct/32 wrong/144 withheld; shifted 60/180/144; blind replacement 120/120/144. Full per-arm/profile counts are in `results/v10_m2/summary.json`.

### Cost and scientific limits

Complete adaptive/fixed arms each require 6,912 source action receipts and 3,456 reference receipts; additional validation actions 576/512, validation references 384 each, all-profile target actions 2,640/2,384. Adaptive/fixed exact tree search counters: 1,968/2,928 nodes, 4,416/6,720 prefix reads and 4,800/10,176 label reads. Sparse adaptive/fixed require 5,184 source actions and 2,592 source reference receipts each, 150/138 validation actions, 96 validation references each, 1,920/1,344 target actions. These totals cover all six families and target profiles. Source collection is expensive (all schedules); one cannot call this cheap autonomous learning or infer compute efficiency from different counters. The final output readout is a binary tree under supplied primitives, not a newly discovered universal cognitive primitive or a new physical measurement device. No learned acquisition of the calibration protocol, action scope, reference meaning, or search procedure. No transfer across independently authored domains, sustained capability chain, reciprocal development, general source-trust discovery, open-ended intelligence or AGI demonstrated.

## Reproduction and independent audit

```sh
python -m unittest discover -s tests -p test_instrument_v10.py -v
python -m ix_zero.instrument_v10_experiment --trials 8 --out .ixzero-v10-m2.json.gz
python tools/verify_instrument_v10.py .ixzero-v10-m2.json.gz --replay
python tools/verify_milestone1_parent.py
python tools/reconstruct_v9.py --ancestors
python tools/verify_release.py
```

The verifier independently checks receipt chains and explicit history equations for all host readings and labels; enumerates all 27 complete action tree shapes (nine fixed schedules) with terminal pruning to verify exact optimization; checks validation decisions, executable target traces, scores, and aggregate receipt counts. It audits the 480 tool records, 96 source corpora, 6,048 source episodes and 18,144 receipts, 2,400 validation episodes and 4,290 receipts, and 19,200 target outcomes with 10,800 action receipts. Total distinct archived receipts: 33,234. This is an independent implementation in the same development environment, not a third-party replication. Search work counters are checked by exact fresh replay, not by the alternate optimizer. Full canonical uncompressed JSON replay matches byte for byte, digest `8dfca0c3d7d991e4b265ff115ed9a2dc40de8178f593930ede003affc6e1184e`. Compressed byte equality across gzip implementations is not required. The final campaign was frozen after a one-seed preflight and explicit addition of direct/sparse controls; the archived exploratory initial pilot is a superseded schema and not replayable as the final protocol. The final seed set includes the smoke seed, not an independent confirmation.

27 new focused tests passed locally, and all 641 earlier tests passed in a separate run on Linux/Python 3.13.5. The one-seed CI smoke and independent audit passed even with site packages disabled. No hosted CI or full inherited non-unit-test matrix rerun. See retained logs. M3 requires separate authorization and must establish acquisition of a different tool via causal removal/restoration, matched sham and evidence replay; this milestone establishes only a bounded precursor.

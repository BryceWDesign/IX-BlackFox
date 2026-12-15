# v10.0.0 milestone 4: reciprocal development and continuity

**Objective: Zero can become the developer of its own intelligence.**

This is a bounded experiment, not an AGI demonstration or final release. The mechanism is opt-in. All prior code and research remain recoverable. No pretrained weights, external inference, new host authority, paid computation or source-code rewriting were used.

## Implemented mechanism

`ix_zero/reciprocal_v10.py` accepts static binary readings and distinct host-granted reference measurements. It checks receipt lineage, missing observations, duplicate episodes, grant boundaries and the binding of each reference to the raw trace. It compiles the relation from the **actual M3 acquired B table**, whose entries call the previously acquired A at two different slots; it does not use B's predictions as reference truth. The acquired C table depends on B and A. The old A behavior is obtained by executing its actual learned program on the eight finite inputs. Local repair enumerates its twelve distinct port permutations and output complements; full repair enumerates all 256 binary maps. Every consistent candidate is retained; a truncated search cannot assert uniqueness. A candidate is a scoped proposal, not a certificate of external truth.

The host supplies a star of seven pair reference observations and one unary anchor. The acquired relation constrains candidate A's outputs on the measured raw inputs. Complement ambiguity persists with no anchor. The proposed replacement must pass fresh unary validation; a replacement tree is synthesized using the existing exact raw-tree optimizer. Descendants are content-addressed again with substituted dependency IDs, without editing prior bytes. The campaign runs a provisional bank against fresh host labels, and only then records the admitted bank with actual descendant validation provenance. Unrelated tool bytes and the old bank remain intact; a failed proposal quarantines A and dependent B/C in that context, rather than deploying stale tools. `rebind` itself is a low-level constructor, not an admission guarantee; the reference validation and commit orchestration are implemented in `run_arm` in the experiment. The host, not Zero, supplies the context, reference access and static-scope contract. Dynamic/unconfirmed static scope is refused before probes, not solved. No automatic context classifier or independent source trust has been implemented.

## Protocol

`reciprocal_v10_experiment` recreates the M3 A, B, C and unrelated tool from actual separate calibration and validation episodes on each of four seeds (74001–74004). Twelve authored profiles, ten arms each. All eight raw unary inputs, 32 seed-shuffled distinct pair inputs and 64 triple inputs are evaluated per active chain. Validation repeats this finite sampled support in newly initialized episodes; not independent held-out domains. Rejected chains receive explicitly counted withheld outputs without running tools. The old bank is re-executed on the original native context after all repair arms. Comparisons share the recorded sparse evidence; the fresh-direct comparator gets a deliberately different and stronger direct-reference grant (eight direct labels instead of one unary and seven pair labels). The supplied-relation full comparator gets the identical algebraic relation without using learned B. Removal excludes its relation during repair, restoration deserializes the prior bank, and the sham substitutes a constant relation with the same source observations. Frozen retains the stale chain as an unsafe comparison; guarded-old only retains the old mapping if supported by its local search and direct validation.

## Results: correctly calibrated changed profiles

Across swapped data ports, moved selector, global inversion, parity mapping and majority mapping, four seeds produce 2,080 requested A/B/C outcomes per arm. Full source and validation costs and per-profile results are in `results/v10_m4/summary-reciprocal.json` and raw records.

| Arm | Correct | Wrong | Withheld | Target raw probes |
|---|---:|---:|---:|---:|
| Frozen chain | 1018 | 1062 | 0 | 10560 |
| Guarded old chain | 0 | 0 | 2080 | 0 |
| Acquired B + local edits | 1248 | 0 | 832 | 6336 |
| Acquired B + full map search | 2080 | 0 | 0 | 12116 |
| Supplied relation + full search | 2080 | 0 | 0 | 12116 |
| Fresh direct full search | 2080 | 0 | 0 | 12116 |
| Acquired relation removed | 0 | 0 | 2080 | 0 |
| Acquired relation restored (local) | 1248 | 0 | 832 | 6336 |
| Constant sham relation | 0 | 0 | 2080 | 0 |

This is a causal bounded feedback effect in the restricted learner, not proof of a new computational principle. The acquired B relation helps repair earlier A, and revalidated B/C are usable with repaired A. The supplied relation produces identical behavior, and direct recalibration is cheaper when its different reference grant is available. Local repair cannot represent parity or majority; broader search recovers them but uses more raw probes in deployment (its optimized trees take more reads for these functions). Local repair and restoration are matched, not full-vs-local comparisons.

Costs for the five changed profiles: 900 source raw probes and 160 references per sparse arm; local repair checks 240 maps/519 constraints and consumes 288 direct validation raw probes/96 references for accepted candidates. Full repair checks 5,120 maps/10,200 constraints and consumes 480 direct validation raw probes/160 references, plus 12,276 raw descendant-validation probes and 2,240 descendant-validation reference reads (including the unrelated tool). Fresh direct full consumes 480 source raw probes/160 direct references plus the same later costs. Source A calibration across four seeds consumes 576 action reads and 288 references, plus 64/32 validation; B/C/unrelated acquisition consumes 20,064 source raw reads, 2,336 source references, 13,344 validation raw reads, 2,336 validation reference reads, 852 candidate checks and 16,098 row checks; prior diagnostics add 16,256 raw reads. All such shared prior cost is charged as an explicit separate inventory, not assumed free. Program-tree fitting work is retained per repair. Counters are not CPU time, and the reference modalities need not have equal real-world cost. No full-cost superiority established.

## Failure and continuity controls

- Without unary anchor, exactly two opposite maps survive per seed in full relational search (8 total); all requested chain outputs withheld. Blind conflicting direct anchors refute the entire finite bank. Denials and declared dynamic scope do not create evidence.
- Biased pair reference in acquisition is detected by correct direct validation; relational repair withholds. Fresh direct acquisition remains effective in that profile. Consistently false direct acquisition and validation references are **not** detectable by these checks. Full relational repair makes 32/32 wrong A outcomes and 256/256 wrong C outcomes while B's 128 pair predictions remain correct (global complement leaves parity unchanged). All false outcomes are preserved. The unrelated control remains correct.
- Old native bank remains byte-unchanged and solves all 448 retained-native requests (4 seeds × 112 including unrelated); all active unrelated tools are unchanged. This is explicit version isolation, not demonstrated autonomous lifelong retention or context recognition.
- All profiles, primitives, reference topology, cost conventions, static interface and repair language are authored. No ability to create independent sensors, resolve unavailable evidence, repair arbitrary relations, solve non-resettable worlds, or discover novel neural architectures has been demonstrated.

## Neural-method selection

`ix_zero/reciprocal_neural_v10.py` trains a network from scratch on receipt-derived features from 88 source repair episodes (only eight full-only successes). Its seven features summarize direct and pair coverage, old-model mismatch and which ports differ; no profile name or target label enters its inputs. It uses the existing custom NumPy MLP for 80 steps, transfers its tensors into PyTorch for 80 more, and uses the resulting parameters for target method selection. Actual source repair comparisons and independent validation supply labels. The network selects local or full search; full exact scoped search and fresh validation still apply. The target has 48 profiles over four separate seeds, including the majority map absent from training. This is authored method selection, not learned architecture synthesis. All validation and inference remain CPU only.

| Method | Correct | Wrong | Withheld | Maps checked |
|---|---:|---:|---:|---:|
| Fixed local | 128 | 32 | 224 | 576 |
| Fixed full | 192 | 32 | 160 | 12288 |
| Untrained network | 192 | 32 | 160 | 12288 |
| Trained custom | 128 | 32 | 224 | 576 |
| Custom + PyTorch continuation | 128 | 32 | 224 | 576 |

384 requested unary outcomes per method. Both trained models always select local search; untrained selects full. The learned selection loses 64 correct answers at the same wrong count. Source imbalance is explicit, not evidence that neural learning is generally harmful. Source data collection (including unused full-reference comparison rows) consumed 6,960 raw reads and 1,944 reference attempts, source searches 23,584 maps/38,650 constraint checks, and training 14,080 row updates, in addition to a separate shared prior-acquisition corpus. The neural arm is not privileged in the reciprocal engine. Do not treat its lower target cost as improved learning. Independent NumPy mathematical audit matches custom and final parameters within 2.22e-16 maximum absolute error on the tested runtime. Both full artifacts replay byte-identically locally; cross-platform exact floating-point replay is not asserted.

## Reproduction

```sh
python -m unittest discover -s tests -p test_reciprocal_v10.py -v
python tools/verify_reciprocal_v10.py results/v10_m4/reciprocal.json.gz --replay
python tools/verify_reciprocal_neural_v10.py results/v10_m4/neural-selection.json.gz --replay
python tools/verify_milestone3_parent.py
python tools/verify_release.py
```

Neural verifier requires NumPy; neural replay also requires PyTorch. The symbolic experiment and verifier run with site packages disabled. Full inherited non-unit CI commands and hosted cross-platform workflow have not been rerun. Earlier exact package inventories are preserved. The earlier one-seed exhaustive preflight is retained separately, not a replay target for the final protocol. The final independent audit recomputes candidate sets, M3 acquisition provenance, receipt interpretation, descendant rebindings, validation and outcomes. Neural audit independently reconstructs training and inference math. Both audits also provide optional fresh canonical replay. The final scientific question remains unresolved: no demonstrated full-cost, independently authored cross-family learning advantage or self-sustaining growth. Milestone 5 requires separate authorization.

# IX-Zero v10.0.0 — Cognitive Capability Formation (five-milestone research release)

**Objective: Zero can become the developer of its own intelligence.**

Version 10 is a new research campaign, not an AGI claim. The published v9 distribution is a frozen scientific baseline. Milestone 1 began the cumulative-capability hypothesis with evidence-first readout, executable grid composition, source-validated reusable procedures, and a from-scratch custom/NumPy/PyTorch ranking experiment. The strongest public evaluation results do not establish any developmental advantage; see the full positive and negative evidence in [milestone 1](docs/V10_MILESTONE1.md).

Milestone 2 adds [executable instruments of inquiry](docs/V10_MILESTONE2.md): bounded action/observation trees acquired from actual calibration interventions, independently checked and reused in fresh episodes. The adaptive learner recovered 256/320 native outcomes versus 224/320 for a strong fixed planner in the complete correctly calibrated/ambiguous controls, with more actual target probes. Sparse calibration and changed-world controls expose limitations, including wrong conditional outputs under false references and drift. No causal acquisition of a second tool or general intelligence demonstrated.

Milestone 3 adds [causal cumulative capability formation experiments](docs/V10_MILESTONE3.md). A bounded acquired instrument A enables B, and B enables C, in an authored open task inventory. Removal and sham interventions block the restricted learner; restoration rescues it. Optimized raw decision trees match native accuracy and target probes, and recorded raw evidence rescues later acquisition without online tool reuse. This supports evidence mediation and bounded compositional reuse, not a unique mechanism or general intelligence.

Milestone 4 adds [reciprocal repair and continuity](docs/V10_MILESTONE4.md): an acquired relation B constrains repairs of its earlier dependency A, and freshly validated descendants are rebound. Full repair recovered all 2,080 correctly calibrated changed-profile chain outcomes, but a supplied relation and fresh direct recalibration matched it; false references still caused failures. A locally trained neural method selector failed to beat fixed full search. This is bounded reciprocal development, not general autonomous intelligence.

Milestone 5 adds a single [host-bounded lifecycle](docs/V10_MILESTONE5.md) for acquisition, monitored execution, quarantine, reciprocal repair, and retained-context replay. It exposes the existing evidence-first and grid paths through the same API. Public rule and ARC challenges and strong raw-tree controls constrain the scientific claims. Independent blind task families remain outstanding; no AGI or general full-cost learning advantage is claimed.

- [Final milestone protocol and scientific limits](docs/V10_MILESTONE5.md)
- [Final raw campaigns, audit and verification](results/v10_m5/)
- [GitHub delivery instructions](docs/GITHUB_DELIVERY_V10.md)
- [Milestone 4 protocol, results and limitations](docs/V10_MILESTONE4.md)
- [Milestone 4 raw campaigns and audit](results/v10_m4/)
- [Milestone 3 protocol, results and limitations](docs/V10_MILESTONE3.md)
- [Milestone 3 complete and restricted-source campaigns](results/v10_m3/)
- [Milestone 2 protocol, results and limitations](docs/V10_MILESTONE2.md)
- [Milestone 2 raw campaign and audit](results/v10_m2/)
- [Research objective, falsification tests and staged roadmap](docs/V10_ROADMAP.md)
- [Milestone 1 protocol, results and limitations](docs/V10_MILESTONE1.md)
- [Raw campaign and independently verified evidence](results/v10_m1/)
- [Reconstruct exact v9 baseline](tools/reconstruct_v9.py)

The new modules are opt-in. The inherited runtime and prior experimental programs remain available unchanged. No pretrained models, external inference, autonomous host code rewriting, network propagation or new permissions are introduced. The numerical dependencies are optional and run on CPU in the tested configuration. This is the final cumulative engineering handoff for v10.0.0, not a successful AGI experiment. It has not been pushed to GitHub.

## Run final lifecycle from the repository root

```sh
python -m unittest discover -s tests -p test_lifecycle_v10.py -v
python -m ix_zero.lifecycle_v10_experiment --trials 1 --out .ixzero-v10-m5.json.gz
python tools/verify_lifecycle_v10.py .ixzero-v10-m5.json.gz
python -m ix_zero.lifecycle_arc_v10 results/v10_m1/campaign.json.gz --limit 64 --out .ixzero-v10-m5-arc.json.gz
python tools/verify_lifecycle_arc_v10.py results/v10_m1/campaign.json.gz .ixzero-v10-m5-arc.json.gz
```

The grid path needs the optional NumPy dependency to use the frozen locally trained network; PyTorch is needed for new backend training, not inference from its exported numeric parameters. The lifecycle has explicit host-supplied context, static grants and calibration references. It cannot automatically translate grid macros into binary-slot instruments.

## Run milestone 4 from the repository root

```sh
python -m unittest discover -s tests -p test_reciprocal_v10.py -v
python tools/verify_reciprocal_v10.py results/v10_m4/reciprocal.json.gz --replay
python tools/verify_reciprocal_neural_v10.py results/v10_m4/neural-selection.json.gz --replay
```

The neural audit requires optional NumPy, and neural replay requires PyTorch. The symbolic audit is standard-library-only.

## Run milestone 3 from the repository root

```sh
python -m unittest discover -s tests -p test_cumulative_v10.py -v
python -m ix_zero.cumulative_v10_experiment --trials 4 --out .ixzero-v10-m3-full.json.gz
python tools/verify_cumulative_v10.py .ixzero-v10-m3-full.json.gz --replay
python -m ix_zero.cumulative_sparse_v10_experiment --trials 4 --out .ixzero-v10-m3-sparse.json.gz
python tools/verify_cumulative_v10.py .ixzero-v10-m3-sparse.json.gz --replay
python tools/verify_milestone2_parent.py
python tools/verify_release.py
```

The new symbolic experiments run without optional numerical libraries. The exact Milestone 2 candidate can be recovered with `python tools/verify_milestone2_parent.py --out <new-directory>`. NumPy, PyTorch and the custom neural engine remain unchanged; the broad CCCF hypothesis remains unestablished.

## Run milestone 2 from the repository root

```sh
python -m unittest discover -s tests -p test_instrument_v10.py -v
python -m ix_zero.instrument_v10_experiment --trials 8 --out .ixzero-v10-m2.json.gz
python tools/verify_instrument_v10.py .ixzero-v10-m2.json.gz --replay
python tools/verify_milestone1_parent.py
python tools/verify_release.py
```

The new instrument module runs without optional numerical dependencies. Existing NumPy, custom engine and PyTorch mechanisms remain present and unchanged. The exact earlier candidate is recoverable with `python tools/verify_milestone1_parent.py --out <new-directory>`.

## Run milestone 1 from the repository root

```sh
python tools/verify_release.py
python tools/reconstruct_v9.py --verify
python -m unittest discover -s tests -p test_capability_v10.py -v
python -m ix_zero.evidence_v10_experiment .ixzero-v10-evidence.json
python -m ix_zero.capability_v10_experiment --source 120 --evaluation 400 --bridge 20 --out .ixzero-v10-campaign.json.gz
python tools/verify_capability_v10.py .ixzero-v10-campaign.json.gz --evidence .ixzero-v10-evidence.json
python -m ix_zero.relational_v10_experiment .ixzero-v10-campaign.json.gz --limit 32 --out .ixzero-v10-relational.json.gz
python tools/verify_relational_v10.py .ixzero-v10-campaign.json.gz .ixzero-v10-relational.json.gz
```

For the neural commands install the optional NumPy and CPU PyTorch dependencies; the tested versions are NumPy 2.3.5 and PyTorch 2.10.0+cpu. For an offline audit of the shipped evidence, use the paths under `results/v10_m1/` instead of regenerating the reports. The public ARC archive was already included in v9 and is not an unseen independent benchmark. See the milestone document for controls and accounting.

---

# IX-Zero v9.0.0 — Developmental Cognition Research Release

IX-Zero investigates developmental cognition: acquiring evidence, constructing and revising representations, and testing whether learning methods can improve through experience. Version 9.0.0 adds an **opt-in finite-scope epistemic inquiry layer** to the preserved v8 runtime. It retains competing hypotheses, records explicit evidence-based refutations, separates calibrated observations from duplicated reports, reconstructs representations within a bounded native grammar, and preserves uncertainty during evidence replay and memory retrieval. No external pretrained models or AI inference are required.

### v9 research entry points

```sh
python -m ix_zero.development_v9 --trials 1 --check --out .ixzero-v9-ci.json
python tools/verify_v9_evidence.py .ixzero-v9-ci.json
python tools/reconstruct_v8.py --verify
```

The library API in `ix_zero.cognitive_v9` supports bounded host-granted observations, conditional forecasts, fresh audit, reconstruction, snapshot folding/replay, reference revalidation and local dependency invalidation. `ix_zero.development_v9` contains a synchronous development scheduler and a controlled experiment comparing investigative policies. The established native CLI and its promotion gates remain unchanged.

See [v9 architecture and experiments](docs/COGNITIVE_DEVELOPMENT_V9.md), [research scope and checkpoint traceability](docs/V9_RESEARCH_SCOPE.md), [release verification](docs/RELEASE_VALIDATION.md), and [v9 raw evidence](results/v9_development/). Version 9 is a research candidate, not demonstrated AGI, autonomous cognitive mechanism invention, or deployment authority. Its finite grammar and calibration assumptions are explicit limitations.

## Stage 1: reflective reconstruction (internal v9.0.0 handoff)

The opt-in `ReflectiveInquiry` API adds deeper composition, a finite-scope behavioral-class ledger, explicit diagnosis of missing or disputed representations, fresh precommitted audits, and revalidated reference proposals. It does not replace the earlier learner or infer source authority. See [Stage 1 implementation, results and limits](docs/V9_STAGE1_REFLECTIVE_RECONSTRUCTION.md).

```sh
python -m ix_zero.reflective_experiment --trials 1 --check --out .ixzero-stage1.json
python tools/verify_reflective_v9.py .ixzero-stage1.json
```

## Stage 2: functional embodiment and developmental inquiry (internal v9.0.0 handoff)

The opt-in `EmbodimentInquiry` API discovers functional action/context dependencies in finite resettable simulated environments, preserves rival response models, predicts conditional intervention effects, tracks local access evidence, and tests developmental inquiry orders. A Stage 1 bridge receives actual observation receipts. The adaptive and transferred order heuristics did not outperform fresh joint inquiry; ownership, source authority and AGI are not established. See [Stage 2 implementation, evidence and limits](docs/V9_STAGE2_FUNCTIONAL_EMBODIMENT.md).

```sh
python -m ix_zero.embodiment_experiment --trials 1 --check --out .ixzero-stage2-ci.json
python tools/verify_embodiment_v9.py .ixzero-stage2-ci.json
```

## Stage 3: evidence-driven cognitive organization (internal v9.0.0 handoff)

The opt-in `OrganizedInquiry` API derives exact connected components of observed task constraints, merges and splits logical workers, compares source-local perspectives, and consolidates their evidence without voting. A Stage 2 adapter imports raw observation receipts under a matching host grant. Decomposition reduces counted inference work on matched traces; adaptive probe allocation offers only a marginal predictive gain over centralized inquiry. No general autonomous decomposition, learned specialization policy, source-trust inference or AGI is established. See [Stage 3 implementation and evidence](docs/V9_STAGE3_COGNITIVE_ORGANIZATION.md).

```sh
python -m ix_zero.organization_experiment --trials 1 --check --out .ixzero-stage3-ci.json
python tools/verify_organization_v9.py .ixzero-stage3-ci.json
python tools/verify_stage2_parent.py
```

## Stage 4: continual intellectual development (internal v9.0.0 handoff)

The opt-in `EpisodicStore` API consolidates audited finite-scope inquiry snapshots, restores their rival/evidence ledgers, tracks actual reference-input dependencies, and quarantines affected memories after contradictory host measurements. Frozen probe experience can train bounded data-only scoring compositions, with held-family controls. Recalled candidates recover distinct-count predictions on relabeled inputs, but acquired inquiry formulas do not outperform the strongest fixed controls. Source trust, context identity and the primitive vocabulary remain host/author assumptions. See [Stage 4 implementation and evidence](docs/V9_STAGE4_CONTINUAL_DEVELOPMENT.md).

```sh
python -m ix_zero.continual_v9_experiment --trials 1 --check --out .ixzero-stage4-ci.json
python tools/verify_continual_v9.py .ixzero-stage4-ci.json
python tools/verify_stage3_parent.py
```

## Final five-stage engineering handoff: integrated developmental inquiry

The opt-in `IntegratedInquiry` API connects functional embodiment, reflective expression reconstruction, exact constraint organization, and replay-verified episodic memory through actual host observation receipts. The joint readout retains the union of generated binary behavior classes across model languages, filters it by real direct and parity observations, and distinguishes conditional forecasts from evidence-only implications using an exhaustive finite countermodel diagnostic. No predicted value becomes an observation. The existing native runtime is preserved and remains the default.

The final two-seed campaign (66 target episodes, 132 scored target requests per complete set of arms) exposes important negative results: each of three arms obtains 4 correct, 4 wrong and 36 withheld integrated forecasts. All 24 issued predictions have an explicit contrary binary model consistent with the acquired evidence. Recall and the learned scoring expression do not outperform the fixed controls here. The software is a bounded research implementation, not achieved AGI or demonstrated autonomous intelligence improvement. See [Stage 5 integration and evidence](docs/V9_STAGE5_UNIFIED_INTEGRATION.md), [release validation](docs/RELEASE_VALIDATION.md), and [GitHub delivery](docs/GITHUB_DELIVERY_V9.md).

```sh
python -m ix_zero.integrated_v9_experiment --trials 1 --check --out .ixzero-stage5-ci.json
python tools/verify_integrated_v9.py .ixzero-stage5-ci.json
python tools/audit_integrated_support.py .ixzero-stage5-ci.json --out .ixzero-stage5-support.json
python tools/verify_stage4_parent.py
python tools/verify_release.py
```

## Preserved v8 research findings

| Investigation | Executed authored diagnostic | Limitation |
|---|---|---|
| Grounded instruction acquisition | 6/6 equivalent predictive world models; 288/288 unseen instruction/action trajectories correct after 15 learner-proposed demonstrations; passive control 288 abstentions. | Finite action-sequence lexicon, two authored phrase orders, resettable deterministic worlds, additional developmental observations. Not general language understanding. |
| Cross-representation recovery | 192/192 exact held-out states across four nonlinear transition worlds (remainder and XOR); continuous-only arm 192 abstentions. | Both arms share the continuous development/audit; the bridge additionally uses structural search and a separate audit. Compute and audit costs are not matched. |
| Contingent planning | 16/16 goal outcomes reached across eight authored worlds with an ambiguous start; no common open-loop plan within the same two-step horizon. | Same structural fixture with renamed symbols; deterministic model; not a general strategic benchmark. |
| Acquired probe valuation | A constructed four-feature integer expression transferred to new finite inquiry spaces and identified all 192 targets. | Did not outperform the strongest simple cost-aware controls. Kept experimental and opt-in, not promoted as learning-method improvement. |
| Out-of-family challenge | 128/128 abstentions across four challenge worlds; context-dependent language audit rejected; impossible contingent goal refused. | Division and nested operations remain unresolved at the tested grant. The intended corruption audit was not reached, so no corruption-resistance result is claimed. |
| Objective-first initiative | 60 audited learned finite worlds; 38/38 reachable goals verified, including 27 with no successful offered choice; 22 correct bounded no-plan results, zero wrong proposals. | Project-authored deterministic simulations using the existing contingent planner. Menu-only control is not the prior full engine. |
| Acquired structural productions | Fresh 16-task authored comparison: revised portfolio 240/384 correct, 144 abstentions, zero wrong, versus 192/384 for initial abstract reuse and 144/384 for exact reuse and no reuse. Ten independently in-code checked goal proposals; same-scope changed law repaired with 24/24 correct fresh predictions. | Acquired finite structural templates and authored search-allocation rule. Conditional, reordered-context and complex text-composition cases remain unresolved. No independent task design or universal learning-method superiority claimed. |
| Conditional inference | Fresh 16-task comparison: previous portfolio 240/384 correct; conditional modes each 192/384 correct. Both conditional modes solve the two reordered-context tasks the prior arm misses. | Aggregate regression and negative transfer; opt-in only. |
| Context-conditioned interpretation | 192/288 held-out instruction/action trajectories correct, 96 abstentions, zero wrong; constant-meaning control 288 abstentions. | Four identifiable finite worlds; two observationally aliased worlds unresolved; no general language claim. |
| Model-derived experimental questions | Four-measurement context contrast confirmed; six-measurement changed-law contrast detected and reopened the model. | Authorized finite axes and pre-existing audited model; not independent domain selection or general causal discovery. |
| Learning-method dispatch | Frozen rule 18/48 prospective validation outcomes correct; best fixed control 36/48. | Negative confirmation; learned dispatch not installed. |
| Reference-guided acquisition | Expert-curated executable notes 384/384 correct; self-selected cost-first 240/384; unaided structural control 0/384. | Different available information; authored structured definitions, not ordinary prose. Acquired source preference did not beat fixed controls. |
| Acquired reference repair | 384/384 correct with generic and acquired repair; acquired edit priority reduced prospective counted work 2,204 to 1,376. | Single-edit authored corruptions, training cost exceeds savings in this batch; new error types impose overhead. |

See [structural inquiry and transfer](docs/TRANSFER_INQUIRY.md) for the initial negative-transfer result, fresh confirmation, source acquisition cost and remaining limitations. All new results are project-authored controlled diagnostics. Signatures in these fixtures use simulated roots derived from a common environment; they do not establish independent observer provenance. The full records, unsuccessful trials and frozen source identities are in [results/v8_development](results/v8_development/). See [conditional development](docs/CONDITIONAL_DEVELOPMENT.md) for the latest comparisons, including the negative method-selection result. See [developmental research and limitations](docs/DEVELOPMENTAL_COGNITION.md).

## Architecture

The developmental workspace connects the existing predictive-grounding, continuous semantic and adaptive structural workspaces with evidence-scoped interpretation and recovery. It can originate a discriminating linguistic experiment, transfer an unresolved role-relative component into structural search, synthesize a bounded conditional acquisition program, and plan under finite hidden-state ambiguity. It retains host-authorized measurement and scoped audit boundaries. It does not execute proposed external actions implicitly. A replayable journal records commands, measured responses and result identities. The [initiative extension](docs/INITIATIVE.md) distinguishes actual objectives from proposed methods, searches beyond an offered menu under hard constraints, selects monitoring trajectories, and originates demonstrations for unfamiliar tokens under host grants. The [structural inquiry extension](docs/TRANSFER_INQUIRY.md) uses the same journal and authority model to learn reusable productions, select observations, compare alternative goal inputs, and withdraw or repair contradicted laws.

The [conditional development extension](docs/CONDITIONAL_DEVELOPMENT.md) adds opt-in inference, authorized contrast selection and audited contextual interpretation to the same workspace. Existing native interfaces remain available. The v7 architecture, experimental results, evidence verifiers and historical source inventories are preserved. The exact published v7 tree can be reconstructed with `python tools/reconstruct_v7.py --out ../IX-Zero-v7-restored`.

## Run

Python 3.11+; no mandatory third-party runtime dependencies.

```sh
python -m ix_zero.development_cli --help
python -m ix_zero.research_cli --help
python -m ix_zero.continuous_cli --help
python -m ix_zero.grounding_cli --help
python -m unittest discover -s tests -v
python tools/reconstruct_v7.py --verify
python tools/verify_development_evidence.py --replay
python tools/initiative_campaign.py --check
python tools/verify_transfer_evidence.py --replay-initial
python tools/transfer_confirmation.py --check
python tools/conditional_campaign.py --check --workers 2
python tools/reference_campaign.py --check
python tools/reference_revision_campaign.py --check
python tools/verify_release.py
```

[Developmental workspace](docs/DEVELOPMENTAL_COGNITION.md) · [Continuous semantic interface](docs/CONTINUOUS_SEMANTICS.md) · [Predictive grounding](docs/GROUNDING.md) · [Adaptive interface](docs/ADAPTIVE.md) · [Historical v7 research](docs/RESEARCH_V7.md) · [Release checks](docs/RELEASE_VALIDATION.md) · [Evidence inventory](results/README.md)

See [reference learning and revision](docs/REFERENCE_LEARNING.md) for the new journaled interface, exact replay, positive and negative results.

## Open research

Unrestricted representation-class invention, reliable transfer of newly constructed learning methods, general language understanding, independent curriculum development, full cognitive cooperation, robust causal discovery, broad adversarial reasoning and autonomous real-world research remain unresolved. The added mechanisms expand bounded functionality, not demonstrated general intelligence. Existing external evaluation results remain weak; no new external benchmark improvement is claimed. Full generalization and developmental acceptance gates remain open.

## Rights

Source-available for noncommercial evaluation, not open source. See [LICENSE](LICENSE), [NOTICE](NOTICE.md) and [component licensing](LICENSE-COMPONENTS.md). No production readiness, independent AGI certification or unrestricted external execution is claimed.

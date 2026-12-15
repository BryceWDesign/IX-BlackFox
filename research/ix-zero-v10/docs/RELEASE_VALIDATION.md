# v9.0.0 release validation

The candidate adds an opt-in bounded research layer. The original native source and tests are retained; original modified metadata and documentation are recoverable. The release manifest is regenerated after tests and evidence capture. The existing Ubuntu/Windows Python 3.11/3.13 workflow is retained; new campaign, independent evidence audit and baseline-recovery checks are appended. A locally passing test is not a live GitHub Actions result.

Run:

```sh
python -m unittest discover -s tests -v
python -m ix_zero.development_v9 --trials 1 --check --out .ixzero-v9-ci.json
python tools/verify_v9_evidence.py .ixzero-v9-ci.json
python tools/reconstruct_v8.py --verify
python tools/verify_release.py
```

See `results/v9_development/` for executed checks, scores and remaining verification limits. Historical v8 release validation is preserved at `results/v9_baseline/originals/docs/RELEASE_VALIDATION.md`. All prior workflow commands are still required in CI. The external GitHub matrix is not certified by local execution. Source-available evaluation license and component addendum remain in force; publication requires rights-holder approval.

## Internal Stage 1 continuation (same version)

Stage 1 adds the reflective reconstruction experiment and its separate verifier to CI. See [Stage 1 validation](V9_STAGE1_REFLECTIVE_RECONSTRUCTION.md) and `results/v9_stage1/` for the current 528 prior + 13 new passing local tests (separate runs), deterministic campaign and negative controls. Both new CI commands passed locally; the entire GitHub matrix has not been rerun or certified. Do not publish the internal handoff as the final five-stage release.

## Internal Stage 2 continuation (same version)

Stage 2 adds functional embodiment and developmental inquiry with a separate matrix-based verifier, a byte-replayable eight-seed campaign, and 19 focused tests. The prior 541 tests passed again locally in a separate run. See [Stage 2 validation and limits](V9_STAGE2_FUNCTIONAL_EMBODIMENT.md) and `results/v9_stage2/`. The original v8 and Stage 1 manifests remain recoverable. The hosted GitHub Actions matrix has not been executed; only the new CI commands and specified local checks are claimed here. Do not publish this intermediate handoff as the final five-stage release.

## Internal Stage 3 continuation (same version)

Stage 3 adds evidence-driven organization, an independent exhaustive assignment verifier, a byte-replayable eight-seed campaign, and 20 focused tests. The prior 560 tests passed again in a separate local run. See [Stage 3 validation and limits](V9_STAGE3_COGNITIVE_ORGANIZATION.md) and `results/v9_stage3/`. The original v8, Stage 1 and Stage 2 manifests remain recoverable. Only the new CI commands and specified local checks are claimed; the hosted matrix is not certified. Do not publish this intermediate handoff as the final five-stage release.

## Internal Stage 4 continuation (same version)

Stage 4 adds reversible episodic memory, reference-derived local invalidation, and frozen-probe experience acquisition with a bounded scoring language. The 580 prior tests and 21 new tests passed in separate local runs. See [Stage 4 validation and limits](V9_STAGE4_CONTINUAL_DEVELOPMENT.md) and `results/v9_stage4/`. The original v8 and Stage 1–3 manifests remain recoverable. The prior CI sequence is retained and Stage 4 smoke/audit/recovery commands are appended. Hosted GitHub Actions and Stage 5 unified validation remain unexecuted. Do not publish this intermediate handoff as the final release.

## Final Stage 5 cumulative handoff (9.0.0)

The final stage connects all four preceding research modules through actual measurement receipts and a union of candidate behaviors. The independent two-seed audit, finite countermodel audit, 601 previous unit tests, and 17 focused integration tests passed locally in separate runs. New one-seed CI campaign and both new audit commands passed locally. The 57 inherited non-unit/non-manifest workflow commands were attempted: 54 ultimately passed, including four evidence verifiers rerun after their producer files were available; three expensive full replays exceeded a 180-second limit. The non-replay transfer integrity check and frozen transfer-confirmation and conditional protocol checks passed, which are not substitutes for full replays. Full command logs and original timeouts are preserved in `results/v9_stage5/local-ci-status.json` and `ci-logs/`. Hosted matrix remains unexecuted. See [Stage 5 findings and limits](V9_STAGE5_UNIFIED_INTEGRATION.md), and [GitHub delivery instructions](GITHUB_DELIVERY_V9.md). The architecture remains opt-in and AGI is not demonstrated.

## v10.0.0 milestone 1 candidate

See `V10_MILESTONE1.md` and `V10_ROADMAP.md`. The old v9 content above describes historical verification, not a current v10 release claim. The exact v9 tree is restored and all prior parent checks run on the restored bytes; new version metadata is not substituted for the historical metadata. A separate CPU neural CI job checks the optional numerical backends and bounded experiment smoke. Historical verification gates are retained, with Stage 1–4 parent checks routed through exact v9 restoration. Hosted CI and the complete inherited non-unit-test command matrix have not been rerun for this candidate. This is a private milestone, not authorization to publish.


## v10.0.0 milestone 2 candidate

The exact Milestone 1 inventory is retained (including historical version and manifest), with recovery via `tools/verify_milestone1_parent.py`. The new stdlib-only campaign, independent verifier, and 27 focused tests pass locally; all 641 earlier tests passed in a separate run. The existing workflows remain intact, with new one-seed smoke/audit and Milestone 1 recovery gates. Full eight-seed canonical replay is byte-identical. Hosted CI and all inherited non-unit-test commands were not rerun. See `V10_MILESTONE2.md` and `results/v10_m2/`. This is not the final v10 release.


## v10.0.0 milestone 3 candidate

See `V10_MILESTONE3.md` and `results/v10_m3/`. Exact Milestone 2 recovery via `tools/verify_milestone2_parent.py`; prior recovery gates retained. 668 earlier plus 25 focused local tests passed in separate runs. Complete and restricted-source campaigns independently audited and canonical replayed. New stdlib smoke/audit/recovery commands are appended, hosted CI and the complete inherited non-unit-test matrix have not been rerun. All scientific limitations remain part of the handoff. Not the final v10 release.

## v10.0.0 milestone 4 candidate

See `V10_MILESTONE4.md` and `results/v10_m4/`. 693 inherited plus 25 new focused unit tests passed in separate runs. Both final four-seed campaigns pass independent audits and canonical replays on the local runtime. New stdlib and neural smoke/audit checks passed locally. Exact Milestone 3 recovery via `tools/verify_milestone3_parent.py`. The complete inherited non-unit-test matrix and hosted CI remain unexecuted for this candidate. This is an internal milestone, not publication authorization.

## v10.0.0 final five-milestone engineering handoff

See `V10_MILESTONE5.md` and `results/v10_m5/`. The final frozen-source regression suite passes 733 tests together, including 15 new lifecycle tests. The earlier failed run overlapped an edit to the solver source inventory and is explicitly preserved. Final lifecycle campaign, independent audit and canonical replay, complete public ARC prefix audit, and one-seed/8-task smoke gates are documented in the included logs. Wheel build and isolated install smoke passed. Milestone 4 parent inventory is recoverable with `tools/verify_milestone4_parent.py`; previous recovery gates remain required. The original v9 bytes and v8 ancestry are verified. The full inherited non-unit-test matrix and hosted cross-platform CI remain outstanding. This is a final engineering handoff, not an AGI or independent scientific validation certificate. Version remains 10.0.0.

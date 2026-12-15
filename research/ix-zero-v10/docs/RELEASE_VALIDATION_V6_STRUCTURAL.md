# Release verification — IX-Zero v6.0.0 structural representation continuation

Prepared for publication as the same, previously unpublished 6.0.0 release. Final executable tests were run on Linux, Python 3.13.5. Hosted GitHub Actions on Windows and Ubuntu and an actual Python 3.11 runtime were not available. No push, hosted green claim or AGI certification is made.

| Verification | Actual result |
|---|---|
| Prior Representation Growth archive manifest | 471/471 verified before changes |
| Prior result files | All 259 restored/preserved byte-identically |
| Full unit suite | 402/402 passed (386 retained, 16 new) |
| Final research and test workflow commands | 39/39 passed locally; manifest verification is a separate final command after freeze |
| New structural interpreter and probe mechanisms | Focused tests passed; primary and confirmation campaigns completed |
| Existing checkpoint schema 6 | Generated with unmodified prior candidate, loaded and migrated successfully to schema 7 |
| New checkpoint schema 7 | Native replay, dependency withdrawal and tamper negative controls passed |
| Offline package | Wheel build, installation, package version and native structural command import passed |
| Python 3.11 compatibility | 158 Python sources parsed using Python 3.11 grammar; not a runtime execution |
| Release version and component license | Both 6.0.0; prior grant scope preserved without broadening |
| External ARC-AGI corpus, native Julia/Ada donors and live Internet | Acquisition/runtime unavailable here; no new external score or native donor consensus claimed |

CI originally wrote two replay outputs into archived `results/campaign.json` and `results/validation.json`. That was identified by the byte comparison, not concealed. The original files were restored byte-for-byte. CI now directs those commands to ignored `.ixzero-ci-campaign.json` and `.ixzero-ci-validation.json`; both exact revised commands were rerun successfully, and research outputs matched their earlier replay excluding elapsed-time fields. The other 37 commands are unchanged from the full final run. `results/v6_structural/ci-summary.json` records exact final commands and log locations. The pre-probe and pre-scratch summaries and scratch rerun logs are retained. The additional final CI command `python tools/verify_release.py` verifies each manifest-listed file and version/license alignment after packaging; its local check is performed on the completed immutable manifest, rather than adding a self-referential log to it.

The earlier release verification is preserved as `RELEASE_VALIDATION_V6_GROWTH.md`. The new scientific results and failure boundaries are in `RESEARCH_V6_STRUCTURAL.md`, with raw evidence in `results/v6_structural/`. The prior source freeze records were verified before the workspace's read-only probe-command integration; the final solver and experiment harness were not changed afterward. Final source hashes reflect the adapter and corrected CI paths. The original 30-objective ledger remains authoritative for unresolved research goals.

Engineering success is not scientific validation of general intelligence. The new mechanisms remain finite and authored at substrate level; the failed prefix-scan and zero-filter diagnostics are preserved. Actual evidence-source independence and genuinely independent unfamiliar-domain testing remain unresolved.

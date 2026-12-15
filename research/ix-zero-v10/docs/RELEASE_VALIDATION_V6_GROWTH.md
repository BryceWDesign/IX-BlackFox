# Release verification — IX-Zero v6.0.0 representation growth continuation

Final local execution: Linux, Python 3.13.5. This is the continuation of the unpublished 6.0.0 candidate. Hosted GitHub Actions on Windows and Ubuntu have not been run. No push or AGI claim.

| Verification | Actual result |
|---|---|
| Corrected parent 6.0 manifest | 405/405 verified |
| Final unit suite | 386/386 passed (378 retained, 8 new) |
| Final executable workflow Python commands | 37/37 passed locally |
| Initial regression failure | Public contradiction-command argument mismatch; fixed and complete workflow rerun |
| Previous result files | Retained byte-identically |
| Installed offline wheel | Build, installation, 6.0.0 version and new command import passed |
| Previous checkpoint schema 5 | Generated using unmodified parent, loaded and migrated successfully |
| New checkpoint schema 6 | Verified by tests, including contradiction and tamper negative control |
| Exact earlier coupled cases | Raw replay inputs and outcomes compared against both archived campaigns after removing role-relative entity IDs |
| New representation learner | Authored conditional program synthesis and callable production reuse measured; failures retained |
| License | Existing release-specific 6.0.0 grant scope preserved without broadening; publication remains conditional on rights-holder authorization |
| Independent external ARC, native Julia/Ada donor collaboration, DreamCoder/PushGP and live web | Not established; upstream corpus and runtime access still unavailable here |

Final workflow command exit codes, durations, and raw logs are in `results/v6_growth/ci-summary.json` and `ci-01.log` through `ci-37.log`. The initial failing regression result is preserved separately. `wheel.log` and `parent-checkpoint-replay.log` record installation and migration. Campaign records include final predictions and abstentions, not just aggregate scores. The solver source and harness were hashed before the final campaign; only the workspace adapter was changed afterward to fix the discovered argument mismatch. All four current source hashes are recorded after the fix. The complete earlier v6 validation record is preserved as `RELEASE_VALIDATION_V6_INITIAL.md`.

See [representation research](RESEARCH_V6_REPRESENTATION_GROWTH.md) for measured results and constraints. The 30-objective ledger in [RESEARCH_V6.md](RESEARCH_V6.md) remains authoritative for unresolved scientific gaps. Green CI is an engineering result, not evidence of general intelligence or unrestricted cognition.

Two supplemental larger research campaigns were stopped before they emitted complete results, and are not part of the green workflow or reported scientific scores. Their resource-stop logs are preserved. The two-seed transfer smoke result reproduced byte-for-byte. Larger-search efficiency remains unresolved.

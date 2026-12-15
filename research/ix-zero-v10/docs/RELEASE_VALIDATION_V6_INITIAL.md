# Release verification — v6.0.0 inventive cognition research candidate

Actual local execution: Linux, Python 3.13.5. No hosted GitHub matrix run or push. No AGI claim. See `RESEARCH_V6.md` for scientific boundaries and all 30 remaining objectives.

| Verification | Actual result |
|---|---|
| Parent v5.0 archive manifest | 340/340 verified |
| Parent unit suite | 361 passed before modification |
| Candidate unit suite | 378/378 passed (361 retained, 17 added) |
| Workflow Python command lines | 36/36 passed locally (including new inventive gate) |
| Historical result files | 144/144 byte-identical; two workflow-generated legacy outputs restored from parent after execution |
| Inventive campaigns | Two 12-seed runs, complete records and development failures retained |
| Offline wheel build and installed-package import | Passed; version 6.0.0 |
| Frozen external ARC | Synthetic protocol test passed; external dataset retrieval blocked; no new external score |
| Donor parity and named baseline execution | Not established; Julia/Ada unavailable; DreamCoder/PushGP unrun |
| Live web retrieval | Not established |

Raw verification logs are in `results/v6/`. `ci-summary.json` lists command lines, exit codes and durations. `ci-01.log` contains the final unit suite output. The original release validation is preserved at `RELEASE_VALIDATION_V5_GROUNDED.md`. Manifest verifies distribution bytes, not correctness or AGI. New code has no mandatory third-party runtime dependencies. The component licensing addendum identifies v6.0.0 with the original narrow grant scope unchanged. It becomes effective only upon authorized publication by the rights holder; no publication authorization is inferred. This documentation and licensing correction does not change executable source or experimental results. The historical local CI record predates this correction; archive integrity was reverified after it.

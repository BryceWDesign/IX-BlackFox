# Wave 20: numeric representation discovery and constrained design

Unpublished continuation session 1 of the four remaining development areas. Version 0.8.0 and the original Zero 10.0.0 runtime remain unchanged. This is an advisory research path, not an operational permit, a physical model certification, or a demonstration of general intelligence.

## Implemented interface

`ix_blackfox.engineering.representation.discover` connects the existing Zero `RepresentationMemory` to bounded engineering observations. A host supplies three integer inputs, one integer outcome, disjoint training and query cohorts, two or more audit source declarations, and a bounded search budget. Zero constructs an executable arithmetic representation, possibly conditional, from its retained primitive language; it is not handed the domain equation. Its search can see the coordinates of query and audit inputs and the observed training labels. Its native API receives a precomputed query pool and audit labels; the learner's fit uses training and selected query labels, then evaluates the candidate against the audit outcomes. Held-out scoring inputs and design scenarios are outside that API call. There is no claim of blind external validation or untrusted code isolation for the new in-process learner.

`evaluate` is a separate bounded tree interpreter, with strict integer, operation, branch, arity, depth and size checks. It checks structure of both conditional branches even if one is not taken. The advisory path accepts no arbitrary Python, file access, dependency calls, or authority-bearing statements. It supports only standalone numeric representations (three inputs, one output, generation 1). The report's representation digest is a consistency check, not proof of provenance or authenticity. A candidate's experimental promotion is not BlackFox operational admission.

`DesignSpec` is a machine-readable host requirements contract: two finite design axes, one finite scenario axis, lower and upper outcome limits, and positive cost weights. The design engine constructs every configuration and evaluates each allowed scenario; it records failure modes, feasibility, weighted design cost, worst absolute metric, Pareto front and a deterministic lexicographic recommendation (cost, worst magnitude, then configuration). Infeasible or unpromoted models cannot produce a selected configuration. The finite search is not a general continuous optimizer; the host supplies the variable meaning, bounds, cost model, constraints and scenario set. The software does not infer units or decompose arbitrary prose requirements.

`verify_design` receives the complete proposal and a verifier-controlled reference callable. It reconstructs the exact proposal, rejects modified content, and computes the reference design study using a separate enumeration/front-selection implementation. A verified recommendation requires exact equality of the reference grid, constraints, objectives, failures, Pareto front and selected configuration. Any reference mismatch withholds the selection. Full grid replay costs one reference evaluation per configuration/scenario; no measurement-saving claim. Source credibility, physical fidelity, calibration and scenario completeness remain external assumptions. The assessment is unsigned advisory evidence and **is not** accepted by the existing signed binary registry or gateway cognitive permit. Existing gateway requirements, review, approval, and dispatch restrictions remain unchanged. No tool credentials or operational provider are passed to the numeric learner. Do not use it as a production security boundary.

## Reproduce

After installing the package (or explicitly setting `PYTHONPATH` to its `src` directory):

```powershell
python -m pytest -q tests/engineering/test_representation.py
python examples/wave20/design_campaign.py --output design-campaign.json
```

The output records source/query/audit cohorts, candidate syntax, native work counters, conventional control coefficients, held-out reference rows, all design evaluations, selected configurations, failed and successful searches, and shifted-reference failures. The workflow runs the example on its existing Linux/Windows matrix; those remote runs have not been executed here.

## Results from the authored campaign

All three domains use deliberately simple integer idealizations. Training points are randomly ordered from the 1..7 cube (seed 19), with 40 source labels, 16 available query labels (2 selected), two 16-row audit cohorts and 271 held-out points. The design grid uses values 2..5 on both configuration axes and scenarios 8..10 (outside the training scenario range). Audit sources have distinct declared identifiers but were authored for the same experiment; independence of personnel and truth is not established. The second reference implementation uses repeated addition instead of the direct training formula. Each domain's design constraint limits were revised after the initial development run to rule out the cheapest configuration, so the design benchmark is not preregistered or blind.

| Domain | Learned equation (a, b, s) | Selected design | Feasible configurations | Pareto front size |
|---|---|---|---:|---:|
| Thermal surplus energy | `0 if s <= a else b*(s-a)` | (4, 2) | 2 / 16 | 2 |
| Series-resistor voltage drop | `s*(a+b)` | (2, 4) | 10 / 16 | 3 |
| Net pivot moment | `a*s-b` | (3, 2) | 3 / 16 | 3 |

The 6,000-expression-attempt search setting promoted 1/3 models; the 16,000 setting promoted 3/3. Across the latter three models the independent interpreter scored 813/813 held-out predictions and matched 144/144 design-scenario reference evaluations. All three complete design studies matched the reference oracle. A +1 shift in every extrapolated reference evaluation (with unchanged learned candidates) caused 3/3 design assessments to be rejected, withholding every recommendation; the conflicting reference rows are retained. Additional tests exercise invalid syntax, bounds, missing promotion, corrupted model identity, overlapping cohorts, contradictory audits, infeasibility and tampered proposals.

The stronger conventional baseline is exact rational regression with a full degree-two feature basis and all directed hinge-by-third-variable interactions. It received the same 40 source and two acquired labels per domain, with the same audit gate. It matched 813/813 held-out and 144/144 extrapolated design predictions. Exhaustive direct reference enumeration matched the three design selections. Thus the benefit of this experiment is a functioning learned-model-to-design path, **not** superior learning, computational efficiency, or lower verification cost. Per larger-budget run Zero reported 16,000 expression attempts and 4,266 predicate attempts; the control used 17,187, 17,187 and 17,221 counted rational arithmetic operations, respectively. These work units are not equivalent, and do not count the same operations or establish a matched compute budget. Each domain generated 343 host formula labels and performed 1,021 separate reference evaluations including duplicate scoring, the direct oracle and shifted-reference control. No physical measurements were made.

## Remaining boundary

Still needed: cumulative transfer and reconstruction of *numeric* representation dependencies through the governed capability lifecycle; independently authored tasks with novel structures and unknown domains; broader, dimensional, uncertainty-aware and continuous engineering modeling; matched wall-time, memory and acquisition budgets; security and provenance controls for the numeric worker; exact signed admission and promotion policy if any numeric proposal is permitted to influence operational execution; release-gate execution. General representation invention, cross-domain superiority, sustained autonomous intellectual development, AGI, physical validation, and full master-directive completion are not demonstrated.

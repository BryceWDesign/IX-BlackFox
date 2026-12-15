# IX-Zero 9.0.0: Stage 1 internal development handoff

The version remains 9.0.0. Stage 1 is an opt-in extension of the preceding research candidate. Stages 2–5 are not authorized by this handoff. The native v8 path and the preceding v9 learner remain unchanged. This is an engineering milestone, not a claim that autonomous general cognition has been achieved.

## Implemented behavior

`ix_zero.reflective_v9.ReflectiveInquiry` constructs new executable expressions using breadth layers of pure pointwise operations. Seed terms are input and bounded constants; the frontier is defined by previously unseen total behavior vectors. At each layer unary composition and binary composition with seeds are allowed, with level-1 pairwise combinations at level 2. All generated total behavior classes are retained, including those refuted by observations. Aliases of a class on the **entire declared finite input pool** are counted and represented by one executable term. No score or output labels select which expressions are generated. This representation is not universal equivalence, and no partial functions, arbitrary new operators or general language invention are claimed. It uses a bounded grammar (depth 1–4, at most 12,000 distinct classes, explicit point-evaluation and comparison work grants). Capping or stopping before the declared depth blocks forecasts. The system may be unable to express the truth even after completing its declared search.

`diagnose()` distinguishes insufficient search, refuted catalog, still-viable alternatives, unavailable distinguishing evidence, and conflicting calibrated receipts. It proposes a permitted measurement or a search layer, never executes actions. Pair separation is computed over distinct finite behavior classes, not syntax counts. It requests host review of contradictory readings instead of guessing whether noise or a law change caused them. A search challenge is required even when a shallow explanation fits; this is an authored policy, not independently acquired metacognition. The declared depth is a host research choice. No sensor is made trustworthy by agreement or inferred automatically.

`freeze()` records a fresh audit commitment only when the generated bank already agrees on the reserved observations. An audit confirms conditional predictions on its measurement scope, not truth everywhere. `propose_reference()` exports a data-only audited term through the existing v9 Reference interface. A new learner must revalidate it; it is not a transferable authority. No external AI inference, executable learned code, network actions or autonomous changes to host permissions are introduced.

## Reproduction

From repository root (Python 3.11+):

```sh
python -m unittest discover -s tests -p test_reflective_v9.py -v
python -m ix_zero.reflective_experiment --trials 2 --check --out .ixzero-stage1.json
python tools/verify_reflective_v9.py .ixzero-stage1.json --replay
python tools/verify_reflective_v9.py results/v9_stage1/campaign.json.gz --replay
python tools/reconstruct_v8.py --verify
python tools/verify_release.py
```

The campaign uses two seeded symbol relabelings of four authored sequence laws, two scalar inquiry controls, and duplicate/misdeclared sensor controls. Four sequence families each use ten development observations, two later observations (frozen only when an existing forecast agrees), and two held-out query inputs. All three representation arms get identical observed labels. The active comparison gets one initial and three additional observations per run. Holdout inputs are known but their labels are unavailable to the learner; these are not external family holdouts. The older v9 comparator is the opt-in CognitiveInquiry wide learner, not the complete native v8 pipeline. Earlier results are preserved separately.

| Matched sequence arm | Correct | Wrong | Withheld | Frozen audits confirmed | Counted work |
|---|---:|---:|---:|---:|---:|
| Prior v9 wide | 4 | 0 | 12 | 2/8 | 1,207,255 |
| Reflective shallow | 4 | 0 | 12 | 2/8 | 100,436 |
| Reflective deep | 12 | 0 | 4 | 4/8 | 4,037,221 |

Deep recovered eight additional correct forecasts on the tail-distinct and absolute-gap families; neither shallow nor the prior v9 wide arm answered them. Length predictions were retained. All outside-language forecasts were withheld. The depth-3 arm's tail-distinct outputs include both 1 and 3 on holdout. The gap outputs include 0, 2 and 3. Gap forecasts became correct after later observations, but no frozen audit was confirmed for those two runs. Counted work includes point-evaluations and checks, not wall time or matched primitive-level operation costs; prior v9 meters differently, so cross-implementation cost ratios are not CPU comparisons.

| Matched active scalar arm | Correct | Wrong | Withheld | Counted work |
|---|---:|---:|---:|---:|
| Random | 12 | 0 | 0 | 40,300 |
| Disagreement | 12 | 0 | 0 | 45,268 |

There is **no demonstrated planning advantage** here. In the duplicated uncalibrated sensor control the learner withheld its forecast. The falsely declared calibrated sensor produced one physically wrong forecast despite a successful frozen audit. This is an explicit counterexample to broad source-trust or intellectual-judgment claims.

The separate verifier recalculated 43,230 term/class representations, 602,736 term-input evaluations, 334 chained receipts and 74 forecast records across 34 runs; it checks pre-audit commitment, evidence-based refutations, matching observation streams, scope and independently specified oracle outputs. A fresh campaign was byte-identical. All 528 prior tests and 13 focused new tests passed locally in separate runs under Python 3.13.5. Remote GitHub Actions and the full Windows/Python 3.11 matrix are not verified at this stage. The CI recipe adds a small Stage 1 campaign and its independent verifier while preserving existing commands.

## Scientific boundary and next stage

The search can construct novel compositions but does not invent the primitive semantics, representation language, or its own diagnostic policy. The finite input catalog is host supplied; a representative retained for one scope is only a proposal in another. It does not establish independent judgment under sensor bias or open-world generalization. Stage 1 closes the bounded engineering tasks described above, not the scientific problem of full metacognition or independent cognitive reconstruction. Retain all unresolved items in the cumulative roadmap. Stage 2, if authorized, will investigate functional embodiment, self/world boundary discovery and developmental curiosity. Do not initiate Stage 2 as part of Stage 1.

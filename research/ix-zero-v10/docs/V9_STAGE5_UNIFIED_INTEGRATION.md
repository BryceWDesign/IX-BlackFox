# Stage 5: unified integration and validation

Final cumulative five-stage engineering handoff, version **9.0.0**. The native v8 runtime and all preceding opt-in interfaces remain unchanged. The new synchronous data-only runtime uses no external pretrained inference, self-modification, network execution, or expanded host permissions. This is completion of the bounded engineering scope, not full realization of autonomous general cognition.

## Executable architecture

`ix_zero.integrated_v9.IntegratedInquiry` is a host-driven session over two binary measurement channels, a finite resettable 2x2, 2x3, or 3x2 action/context space, a direct measurement grant, and a separate XOR measurement grant. The host provides port identity/order, reset equivalence, context and calibration. An initial Stage 2 curriculum chooses direct trials. Stage 1 reconstructs each channel from the actual vector receipt projections and challenges its representation with a declared-depth expression search. Stage 4 selects previously audited memory terms only if they fit the current target's actual warm receipts, then introduces them as candidate terms, not as labels. An acquired or fixed scoring expression ranks further direct measurements. If an actual precommitted reflective audit passes and its finite behavior is unique, its generated term enters the scalar candidate bank, which replays its real direct receipts and needs a distinct later fresh audit before retention.

Stage 3 imports the original vector receipt chain and retains the source origin hash for each unary projection. These derived views do not represent new independent samples. It provides exact factor-bank inference and organization; a separately acquired XOR receipt constrains both channels. The Stage 5 union solver keeps every distinct complete binary behavior from the factor, reflective and scalar languages, including classes specific to only one language, with explicit provenance. Actual calibrated unary and XOR constraints filter the joint model space. The union contains at most 64 distinct signatures per channel and 4,096 pairs. A missing/truncated required catalog or contradictory/no calibrated evidence blocks claims. A legal relational probe can be ranked by actual disagreement in the expanded bank rather than by the narrower factor grammar. No projection of a learned prediction is accepted as a measurement. An actual denial never carries a label.

Retaining a memory requires both the scalar fresh audit and unanimity about its entire finite signature across the enlarged joint bank. Same-context contradiction triggers the existing replayable memory invalidation, not a conclusion about whether noise or real change caused it. Older hypotheses remain proposals, and source/calibration judgments are not learned automatically. All output forecasts have `authorization=False`. The proof of finite enumeration is not a proof that the representation is complete in the world.

`IntegratedInquiry.inspect_support(channel, x)` provides an additional bounded diagnostic: enumerate *all* possible total binary behavior pairs on the finite domain, independently of the generated languages, and filter with actual calibrated receipts. Report whether the generated prediction is entailed by this explicit contract, or exhibit a concrete contrary evidence-compatible table and any still-permitted unattempted measurement that distinguishes that witness from a representative generated model. This is not a general guarantee of identifiability, causal discovery or source reliability. If no distinguishing measurement is permitted, the dispute remains. It does not automatically replace the explicitly conditional generated prediction or confer action authority. The final campaign's support audit is a separate post-hoc evaluation of all issued predictions; the runtime diagnostic has dedicated functional tests.

## Executed final campaign

The campaign uses two source-memory episodes (all six source points actually observed), 4 scalar source-learning episodes from the distinct `twice` and `absolute` laws, and 66 target episodes: two seeded port relabelings, eleven authored target conditions, and three arms (recall + acquired scoring, recall + fixed separation, cold + fixed separation). Target episodes get five direct attempts and at most one actual additional relational measurement; the sixth point is withheld from direct measurement. The `unseen` control also withholds the relational reading at the query point. Other controls include a three-distinct-row rule outside the binary factor language, an independently constructed equality rule outside that language, biased and uncalibrated observations, denials, contradictory parity and a same-context changed law. The rejected initial strict-agreement source experiment is retained separately as a preflight, not independent replication. The final protocol was informed by exploratory testing. Host labels are not exposed to the learner except as actual measurements. Seeded variants are not independently authored task families, and stage 5 cannot directly consume arbitrary ARC grids.

| View (per arm, 44 target requests) | Correct | Wrong | Withheld |
|---|---:|---:|---:|
| Standalone direct-only factor embodiment | 1 | 7 | 36 |
| Organization factor solver with real relation | 0 | 8 | 36 |
| Reflective scalar grammar | 27 | 2 | 15 |
| Scalar memory-candidate bank | 27 | 2 | 15 |
| Strict cross-grammar agreement | 0 | 0 | 44 |
| Unified union before relation | 2 | 2 | 40 |
| Unified union after relation | 4 | 4 | 36 |

All three arms had the same table. The union resolved four correct forecasts on the coupled family and four wrong forecasts on the three-row family in each arm. The equality control's correct scalar prediction and wrong factor prediction remain disputed in the union. Actual relational observations therefore help only conditionally; they can also produce false agreement when generated alternatives omit the truth. Compared with the standalone scalar controls, the integrated readout is substantially worse in correct coverage and error count here. It is opt-in and **not a demonstrated overall learning improvement**. No claim of matched CPU cost or general architectural superiority is made.

The independent exhaustive support audit found a contrary evidence-compatible binary table for **all 24 issued integrated target forecasts** (12 correct, 12 wrong across all three arms). No issued result was forced by the measured evidence alone under the declared unrestricted binary contract. Blanket abstention would avoid errors at the cost of all useful conditional answers in this test. The diagnostic preserves that distinction. The biased observation control still produces wrong scalar outputs; agreeing calibrated sensors do not establish real-world truth.

The two source memory episodes retain four audited terms total. There are 48 compatible target-memory selections across the two recall arms and 3 newly retained target memories. Each of six changed-context target episodes quarantines both prior source memories, using actual new contradictory receipts. The target candidate banks never inherit source labels as target evidence. Each of 66 portable memory archives was restored under an explicit host source policy. The acquired scoring method is exactly `('feature', 0)`, identical to the fixed separation control, with 236,288 training expression-node evaluations and 36 source observations (32 post-anchor). It does not improve prediction or demonstrate acquisition of a superior cognitive method. The stages remain connected through real observations, a reflective-reference bridge, and independently revalidated memory proposals; not every channel or episode can traverse the retention gate.

## Independent verification and reproduction

The independent audit reconstructs the source gain records, 342 primary vector receipts, 746 organization receipts (including 62 relation receipts and the derived vector projections), 1,308 scalar/reflective receipt views, 20,708 reflective semantic classes, 138,871 scalar terms and 957,474 term-input evaluations. It checks the finite grammar closure, receipt and refutation chains, 36 actual reflective-reference bridges, 66 portable archives with 147 archived events (including repeated source records), all 136 scored labels including 4 measured-source labels, and 952 view forecasts. The support audit separately reconstructs all 24 contrary witnesses. Raw and scored evidence is in `results/v9_stage5/`. The 601 previous tests and 17 focused new tests passed locally in separate Linux Python 3.13.5 runs. This is 618 passing tests, not a live remote CI matrix result.

```sh
python -m unittest discover -s tests -v
python -m ix_zero.integrated_v9_experiment --trials 1 --check --out .ixzero-stage5-ci.json
python tools/verify_integrated_v9.py .ixzero-stage5-ci.json
python tools/audit_integrated_support.py .ixzero-stage5-ci.json --out .ixzero-stage5-support.json
python tools/verify_integrated_v9.py results/v9_stage5/campaign.json.gz --replay
python tools/audit_integrated_support.py results/v9_stage5/campaign.json.gz --out .ixzero-stage5-support-final.json
python tools/verify_stage4_parent.py
python tools/verify_release.py
```

The exact replay is meaningful within the same runtime; compressed representations can vary across different zlib builds. The existing Windows/Linux Python 3.11/3.13 GitHub Actions gates remain in place. Local CI statuses and incomplete inherited replays are explicitly reported in the release validation and logs. No live GitHub run or push is performed by this handoff.

## Remaining research

The cumulative thirteen research directions and Dot's twenty-checkpoint findings remain accounted for, with actual mechanisms and recorded negative controls. No stage establishes unrestricted independent discovery of self/world ownership, new computational primitive semantics, generally improved learned methods, autonomous task ontology, independently trustworthy sensors, sustained self-improvement, human/nonhuman cognitive equivalence or general cross-domain learning. The bounded architecture does not demonstrate AGI. Stage 5 has not solved these scientific problems; engineering completion must not be represented as full cognitive realization. Preserve the frozen baseline, opt-in boundary, unsuccessful trials, and private checkpoint archive custody.

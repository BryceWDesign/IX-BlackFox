# Reference-guided acquisition and revision

The reference interface studies task-local knowledge acquisition from technical explanations rather than exhaustive rediscovery of a law. A reference is an untrusted structured definition, not a pretrained model, unrestricted natural-language parser, or executable host script. The host supplies a goal concept, an authorized catalog and a development input pool. The learner requests particular reference IDs, follows dependencies discovered in their contents, constructs a compact executable notebook and originates development measurements. The host controls whether these requests are fulfilled. Only a separately frozen and verified notebook can predict. No implicit network or external action is executed.

## Interface

`python -m ix_zero.development_cli` uses the existing JSON-lines development protocol and a journal-compatible workspace subclass. See [developmental cognition](DEVELOPMENTAL_COGNITION.md) for host authorization, checkpointing and observer configuration. New commands:

- `reference_register`: `key`, `target`, `catalog`, `pool`, optional `policy` (`cost`, default; `acquired`, experimental). Catalog entries have `id`, `concept`, `kind` (`brief`, `manual`, `example`), and positive `bytes` (maximum canonical JSON size). The catalog does not contain the definitions.
- `reference_tick`: `key`, `grant` with `byte_budget`, `queries`, `work`. The learner emits `reference_read` requests containing `episode` and `id` and `reference_measurement` requests containing `source` and `input`. The host responds with `{"observed": ...}`. A read returns `{"concept": ..., "expression": ..., "explanation": ...}`. The expression is a bounded structural term: `arg`, `const`, `call` with a concept and input term, structural unary/binary operations, `if`, or `tuple`. Free-text explanation is retained as part of the content digest but is not interpreted. Invalid or denied reads consume their declared byte grant. The interpreter is pure and bounded; cyclic dependencies are not executable.
- `reference_supply`: `key`, authorized `ids`, `byte_budget` for an initial packet. The same validation and read accounting applies.
- `reference_freeze`, `reference_audit` (`key`, `receipts`), `reference_predict` (`key`, `input`), `reference_challenge` (`key`, `input`, `observed`), `reference_inventory` (`key`). A minimum of three development observations is required before freezing; five or more fresh disjoint audit inputs must agree across the trusted host registry. Receipt authentication does not establish actual independent observer provenance. Predictions are withheld before promotion. Contradictions withdraw predictive authority. A new episode is necessary for a newly authorized catalog.
- `reference_record` (`key`), `reference_policy_freeze`: record completed experience and construct a source-format preference after at least six studies. The preference is opt-in because prospective superiority was not supported.
- `initiative_tick` with `allow_reference_inquiry: true` and the same grant fields can select an eligible reference investigation from registered episodes.

### Revision

`revision_reference_begin` (`key`, `mode`: `generic` or `acquired`) starts an investigation from a failed reference episode, using its available complete notebook hypotheses and retained development observations. `revision_reference_tick` (`key`, `work`, `queries`) proposes a one-node edit of an operator or an integer constant and tests it on at least six development inputs. It does not change the original document; the derived program and source identities are retained separately. Learned edit types can prioritize future hypotheses, with generic fallback. Commands `revision_reference_freeze`, `revision_reference_audit`, `revision_reference_predict`, `revision_reference_challenge`, and `revision_reference_inventory` mirror the reference interface. `revision_reference_record` records a completed repair; `revision_reference_policy` freezes edit preferences from at least six previous studies. `mode: acquired` is explicitly experimental, not an unrestricted self-modification mechanism. All commands use the existing workspace journal and measurement replay.

## Frozen authored studies

`python tools/reference_campaign.py --check` reproduces the first study. Sixteen target tasks across four authored families share the held-out partition across seven configurations (384 predictions per configuration). Eight preceding studies construct a source-format preference. Maximum grants are 1,550 declared bytes, eight development queries and 100,000 candidate-input evaluations per episode; actual utilization varies. The no-reference control uses the existing structural search on eight fixed observations. This is a comparison of acquisition strategies with different information, not a matched-information or wall-time comparison. Curated notes contain executable definitions selected by the evaluator; the learner does not infer arbitrary prose. Source-format reliability deliberately shifts in half the prospective tasks.

| Configuration | Correct | Abstained | Wrong | Declared read bytes | Development queries | Counted evaluation work |
|---|---:|---:|---:|---:|---:|---:|
| Unaided structural search | 0 | 384 | 0 | 0 | 128 | 1,600,000 |
| Supplied unordered packet | 168 | 216 | 0 | 23,389 | 25 | 622 |
| Expert-curated packet | 384 | 0 | 0 | 9,779 | 48 | 816 |
| Selective cost-first | 240 | 144 | 0 | 15,722 | 37 | 742 |
| Fixed manual preference | 312 | 72 | 0 | 16,898 | 42 | 822 |
| Fixed brief preference | 240 | 144 | 0 | 15,722 | 37 | 742 |
| Acquired source preference | 240 | 144 | 0 | 15,722 | 37 | 742 |

The source preference does not outperform the fixed controls. The training cost is 10,005 declared bytes, 14 development queries and 293 counted evaluations. This negative result remains frozen. None of these arms is a full-system external benchmark. The experiment uses simulated trusted observer roots drawn from a common deterministic environment. No independent observer claim is made.

### Acquired edit operators

`python tools/reference_revision_campaign.py --check` reproduces a second study. Eight prior tasks yield six audited instances of the `add` to `sub` edit and two of a `+1` integer constant edit. The learned policy is frozen before 16 prospective tasks (384 held-out predictions). Both generic and learned modes start with the same deliberately inaccurate single-edit reference and use the same development grants. The prospective tasks include sequence lengths, numeric compositions, state vectors, and held-back error types. The learned edit prioritization transfers to different expression structures, but this remains an authored single-edit error family. The operator inventory and generic fallback are designed, not autonomously invented.

| Configuration | Correct | Abstained | Wrong | Read bytes | Development queries | Counted work |
|---|---:|---:|---:|---:|---:|---:|
| Unrepaired references | 0 | 384 | 0 | 2,984 | 16 | 272 |
| Generic repair | 384 | 0 | 0 | 2,984 | 96 | 2,204 |
| Acquired edit priority | 384 | 0 | 0 | 2,984 | 96 | 1,376 |

The acquired priority reduces prospective counted work by 37.57% with equal coverage, read cost and developmental query count. The training cost is 1,768 work units, 1,336 bytes and 48 queries; including training, total work is 3,144, exceeding the generic control on this one evaluation batch. Novel error types increase work from 1,064 to 1,100. Full candidate-input blocks are charged conservatively even when evaluation can short-circuit. Interpreter operations, dependency enumeration, byte parsing and wall time are not captured by this work measure. This is evidence for a bounded acquired prioritization strategy, not a claim of net end-to-end speedup, general self-improvement or unrestricted cognitive invention. The prior negative method-selection and source-ranking studies remain valid.

## Research scope

Motivation: interactive task learning and explanation-based generalization investigate skill acquisition from instruction; information foraging studies resource-sensitive information selection. Relevant background: Mininger and Laird, [A Demonstration of Compositional, Hierarchical Interactive Task Learning](https://mlanthology.org/aaai/2022/mininger2022aaai-demonstration/), AAAI 2022; Mitchell, Keller and Kedar-Cabelli, *Explanation-Based Generalization: A Unifying View*, Machine Learning 1, 47–80 (1986); Pirolli and Card, *Information Foraging*, Psychological Review 106, 643–675 (1999), DOI 10.1037/0033-295X.106.4.643. The implementation uses IX-Zero's native structural interpreter and existing audit machinery, not external code from those projects.

The central remaining requirements are interpretation of ordinary unfamiliar prose, reliable selection of external sources beyond an authorized catalog, automatic discovery of the target concept from an open-ended goal, compositional repair beyond one edit, sustained resource-amortized learning improvement and independent evaluation. Both new campaigns are authored; nothing establishes AGI or completion of all developmental objectives.

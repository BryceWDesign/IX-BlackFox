# Conditional inference, contextual grounding and research questions

The development CLI uses `FactorizedWorkspace`, a journal-compatible extension of `CognitiveWorkspace`. The previous default `abstract` inquiry mode is retained. New conditional search is experimental and opt-in; it is not a replacement for the previous portfolio.

## Conditional inference

`inquiry_register` accepts two additional `reuse` modes, `factorized` and `factorized_fresh`. Both preserve candidate expressions according to which observed examples they explain, search for discriminating guards, and combine complementary partial hypotheses into a conditional expression. The former can reuse abstracted fragments of audited programs; the latter does not. These are finite searches over the existing typed expression language and a bounded view generator. They do not invent arbitrary primitives. At least 16 distinct development inputs are required, and an independent-in-protocol frozen audit remains necessary before prediction. The meter counts candidate-input evaluations; branch comparisons are separately counted. Neither is a complete measure of elapsed time or resource cost.

## Originating a model question

Once an inquiry source is registered and audited, the host can authorize finite intervention axes without prescribing a research question:

```json
{"command":"agenda_offer","key":"sensor","axes":[[-5,3],[2,8],[2,4]]}
{"command":"agenda_tick","work":1000,"queries":6}
{"command":"agenda_inventory"}
```

The workspace selects a two-context contrast using its acquired model and available evidence. It requests observations of the same input change in two contexts, compares observed and predicted effects, and can initiate repeated measurements in response to discrepancies. Unresolved contradictions quarantine a model; a persistent contradiction reopens the inquiry. The grant is finite and source-specific. Observations support only the tested contrast, not a general causal graph, independently chosen domain or unrestricted external action.

## Contextual interpretation

After a predictive-grounding episode has been audited, `context_begin` takes unfamiliar `tokens` and optional `expansion` (1 or 2). `context_tick` takes `work` and `queries`; the host supplies `context_demonstration` observations. Each request includes a word sequence, behavioral history and learner-selected suffix. `context_freeze` returns the audit scope; `context_audit` takes fresh scoped `receipts`. `context_compile` takes `input` in the same three-part format and returns a model plan only after audit. `context_challenge` takes `input` and `observed` and can withdraw a contradicted lexicon. `context_inventory` reports acquisition state. A lexicon is unusable if its grounding model changes or loses validity.

The learner does not receive a token-to-action dictionary or hidden state labels. It uses the acquired behavioral model to find informative experiments and stores a finite token-by-state mapping to short action sequences. Compositional interpretation re-evaluates each word at the state reached after the preceding words. It is not general linguistic semantics or transfer to unknown behavioral states. Indistinguishable action effects can prevent acquisition even when a behavioral model is correct.

## Learning-method experiment

`method_study` (`work`) selects an eligible audited prior source not already studied and compares two actual synthesis procedures on disjoint fit and developmental validation observations. `method_construct` constructs a small decision rule from accumulated study records; the rule is frozen before prospective studies. `method_confirm` checks it against both fixed alternatives; `method_inventory` reports its status. The studied procedures, feature language and candidate rule space are authored. These commands do not install a learned dispatch rule into live acquisition. The negative confirmation below is retained.

## Frozen campaign

`results/v8_conditional/protocol.json` freezes source identities, task seeds, partitions and grants. `campaign.json` contains source acquisitions, observations, model/audit records, raw holdout outcomes, contextual demonstrations, contrast measurements and method studies. Run `python tools/conditional_campaign.py --check --workers 2` to reproduce the record without replacing it.

Sixteen structural targets in eight authored families use 30 pool inputs, 20 audit inputs and 24 held-out inputs each. Each arm receives the same maximum of five ticks with 180,000 work and 12 query units per tick. Actual use differs; the conditional modes need more development observations. Two source acquisitions, shared by the reuse arms, cost 233,676 candidate-input evaluations and 16 queries. Fixture receipt identities do not establish real observer independence.

| Structural arm | Audited targets / 16 | Correct / 384 | Abstain | Wrong | Target queries | Target evaluations |
|---|---:|---:|---:|---:|---:|---:|
| Previous abstract portfolio | 10 | 240 | 144 | 0 | 155 | 11,071,274 |
| Conditional portfolio, no reuse | 8 | 192 | 192 | 0 | 240 | 12,073,044 |
| Conditional portfolio, fragment reuse | 8 | 192 | 192 | 0 | 246 | 11,839,837 |

The two conditional modes solve both reordered-context tasks that the prior arm misses. All arms solve both conditional and nested-conditional tasks. The prior arm solves both opaque-context and unrelated tasks that fragment reuse misses. Fresh conditional search solves the unrelated tasks but not the composed tasks. All arms abstain on the complex text-composition and opaque-hash tasks. Fragment reuse has no aggregate coverage advantage over fresh conditional search. The prior portfolio remains the default; the new modes are useful complementary hypotheses, not demonstrated superiority. The 384 outcomes per arm come from 16 paired tasks, not independent task samples.

In the first conditional world, the agenda selected four authorized inputs and confirmed context-dependent effects. A later changed-law contrast used six observations, including repeat measurements; it withdrew predictive authority and reopened the inquiry. Reacquisition was not measured in this particular episode.

Six language worlds (two cycle, two irregular, two aliased-action) use an audited model, three unfamiliar tokens, six behavioral states and 48 fresh multiword instructions per world. The constant-meaning control receives the same demonstrations. Four identifiable worlds resolve all 18 token/state mappings from 18 developmental demonstrations per world, then pass fresh audits. The contextual arm returns all 192 correct instruction/action trajectories in these worlds; the constant-meaning arm abstains on all 192. In the two aliased-action worlds, both arms abstain on all 96. Overall: contextual 192 correct, 96 abstentions, zero wrong; control 0 correct, 288 abstentions, zero wrong. This measures finite contextual composition, not arbitrary language or causal understanding.

The method study compares eight training tasks and eight prospective tasks from different authored families. Each has 18 fit and six developmental validation observations. The learned rule is frozen after training; it is not tuned on confirmation.

| Prospective procedure | Correct / 48 | Abstain | Wrong | Candidate-input evaluations |
|---|---:|---:|---:|---:|
| Fixed global | 0 | 48 | 0 | 1,440,000 |
| Fixed factorized | 36 | 12 | 0 | 662,868 |
| Acquired dispatch rule | 18 | 30 | 0 | 1,045,350 |

The study expends 4,324,824 candidate-input evaluations across its comparisons. Confirmation returns `not_supported`. No superior self-developed learning policy is established. The rule must not be enabled on the strength of training performance alone.

These are project-authored diagnostic experiments. They do not establish external generalization, broad independent research agency, or general intelligence.

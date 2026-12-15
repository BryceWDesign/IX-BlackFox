# Structural representation, recursive decomposition and generated experiments — IX-Zero 6.0.0

The purpose is to investigate independently acquired computational abstractions and alternative paths when an existing representation is inadequate. This continuation preserves the earlier v6.0.0 release candidate's evidence, all existing capabilities and its evaluation license. It is not unrestricted representation invention or AGI. No pretrained model, remote inference API or arbitrary host code execution is used by the added mechanisms.

## Native computational mechanisms

`ix_zero/structural.py` introduces an interpreter and synthesis search over bounded, variable-length heterogeneous trees of integers, strings and sequences. Generic primitives include access, concatenation, projection, arithmetic, comparison, map, filter, grouping and fold. The implementation synthesizes executable expressions and local element expressions from examples, retains alternative hypotheses, and uses disjoint training, measurement and audit partitions. Output length and nesting can differ from input length and nesting. Grouping keys and observed symbolic constants can be inferred rather than receiving a named reference rule. The vocabulary and types remain authored; a learned program is an extension of this substrate, not a wholly new machine language.

The `discover` function tests a positional alignment hypothesis using fitting observations. If identical subinputs imply inconsistent suboutputs or no exact lifted explanation is found, it investigates reversed alignment. If a lower-depth consistent relation is possible, it creates a subproblem, recursively synthesizes a program for it and lifts that program back into the parent problem. Every subproblem candidate and lifted validation is charged against the per-round candidate-attempt cap. A lifted candidate must explain the original observations, not only its child observations. Both local and lifted candidates are ranked by structural expression cost. This is a bounded hypothesis-driven decomposition strategy, not unrestricted decomposition of arbitrary goals. Alternative alignments are authored generic symmetries. The search is incomplete and can discard a correct explanation through pruning, cost ranking or observational equivalence. Actual runtime work differs by candidate and input, so the cap is not a compute-match guarantee.

A promoted structural program becomes a reusable callable production. A later search can apply it to a whole structure or as a local transformation inside map/filter/group. `translate_flat` converts promoted mixed-tuple programs from the retained `RepresentationMemory` into metered structural interpreter terms, preserving their argument bindings, conditionals, output schema and dependencies. This supplies a native bridge rather than external model assistance. Translation is subject to the structural interpreter's tighter data, depth and fuel limits; exact semantic equivalence was tested on a bounded arithmetic model, not proven for every possible program. Contradiction withdraws downstream structural programs, including descendants of invalidated flat models. The bridge is one-way (flat to structural); full architecture-wide interoperability remains open.

`ix_zero/structural_probes.py` generates hypothetical new observations by changing values, sequence lengths/order, and recombining observed inputs. It ranks proposed experiments using greedy partition disagreement among currently fitting hypotheses and a structural novelty tie-breaker. The host must judge the proposed input's validity and return an actual measurement. No proposed answer is promoted or recorded as evidence. The proposer is read-only; actual observations are subsequently supplied through the learning API. A candidate must be defined on the proposed input scope during search, which can discard partial-domain hypotheses. Disagreement over surviving models is not calibrated information gain; shared omissions can cause poor query selection. The failed zero-filter experiments illustrate this.

## Limits and engineering protections

- A value is limited to 256 tree nodes, depth 8, sequence length 64, integer magnitude 10^9 and string length 80. The pure interpreter meters each candidate evaluation with 8,192 instructions and depth 32. These are resource and engineering bounds; the search still has an authored finite grammar.
- The episode accepts 3–32 fitting examples, up to 64 pool inputs, 3–32 common audit inputs, and 2–7 observer records. Duplicate/overlapping inputs and invalid provenance are rejected. Candidate search accepts 64–30,000 attempts per round, 1–4 search stages, width 4–48, decomposition depth 0–3, and 0–16 measured pool queries. At most 32 learned structural keys and bounded production generations are maintained. The total episode can run additional search rounds after a measured query eliminates all candidates. Counts and limits are reported; candidate attempts do not equal wall-clock time or actual instructions across arms.
- Audit inputs and outputs are not used to construct or rank structural candidates. The chosen candidate is frozen before audit outcomes are consumed. A failed audit cannot be used to pick a replacement candidate; a fresh learning episode and independent evidence are required. Changing valid audit labels or input scope leaves candidate and search traces unchanged in tests. Unqueried pool labels do not enter selection. Unanimous labels and disjoint *declared* roots are required for promotion; actual source independence is not verified. Synthetic duplicated observer labels are not independent real-world measurements.
- The system can abstain. Structural data can still be semantically incomplete. This does not eliminate common-mode corrupted evidence, hidden regime changes, or false extrapolation. No automatic Python-source edits, evaluator edits or authorization bypass are enabled.

## Native machine interface

`ResearchWorkspace` now offers `structural_inquire`, `structural_predict`, `structural_inventory`, `structural_challenge` and `structural_probes`. The typed `task` dispatcher routes qualifying nested/variable-width tree packets to the structural learner; fixed-width historical tuple routes remain. The Mirror reports observed structural failures and active production counts. The workspace checkpoint schema is 7, with backward-compatible replay of schemas 1–6. The schema 6 to 7 migration was separately executed using the unmodified preceding candidate. No package version increment: 6.0.0.

Example (request to learn a map on variable-length sequences, not an independent benchmark):

```python
from ix_zero.research_workspace import ResearchWorkspace
w = ResearchWorkspace()
train = [[[2,3],[4,9]], [[1,4,5],[1,16,25]], [[6],[36]]]
audit = [[[7,8],[49,64]], [[0,9],[0,81]], [[],[]]]
report = w.execute({
    'command':'structural_inquire','key':'learned-map',
    'train':train,'pool':[],
    'audit_sources':{'a':audit,'b':audit},
    'provenance':{'a':['simulated-a'],'b':['simulated-b']},
    'stages':1,'query_budget':0,
})
print(report['promoted'])
print(w.execute({'command':'structural_predict','key':'learned-map','input':[10,11,12]}))
```

The duplicated example audit is explicitly simulated. For real evidence, supply genuinely independent measurement sources. A prediction is an extrapolation, not proof on a new input.

## Executed research protocol and results

The source and experiment harness were hashed before each six-seed primary and confirmation run. Development smoke tests preceded the freeze. Final solver code did not change after those campaigns; the workspace adapter later gained the read-only probe command and CI paths were corrected. All tasks are experimenter-authored diagnostics, not independent external AGI tasks. Held-out structures use shifted numeric ranges, lengths and/or new symbols. No final labels are given to the learner. Raw packets, candidate syntax, queries, predictions, observer labels, failures, abstentions and attempt counts are in `results/v6_structural/`. All numbers below combine the two six-seed campaigns, except the explicitly identified follow-up.

| Diagnostic | Correct | Wrong | Abstained | Notes |
|---|---:|---:|---:|---|
| Nested mapping, no decomposition or reuse | 0 | 0 | 384 | One-stage control |
| Nested mapping, recursive decomposition only | 384 | 0 | 0 | No acquired source allowed |
| Nested mapping, source reuse only | 384 | 0 | 0 | Source learning costs extra |
| Nested mapping, combined | 384 | 0 | 0 | Same target cap |
| Flat-to-structural bridge disabled | 0 | 0 | 384 | Same target cap |
| Flat-to-structural bridge enabled | 384 | 0 | 0 | Prior arithmetic program learning costs extra |
| Reversed mapping | 384 | 0 | 0 | Generic alternate alignment |
| Symbolic grouping | 384 | 0 | 0 | Includes novel symbols |
| Symbolic filtering | 384 | 0 | 0 | Known target tag plus other symbols |
| Aggregation | 384 | 0 | 0 | Generic fold |
| Prefix scan | 0 | 0 | 384 | Missing stateful output-generating recurrence |
| Supplied pool, active single query | 288 | 0 | 0 | Ambiguity-rich absolute-value family |
| Supplied pool, seeded random single query | 0 | 0 | 288 | Same candidate cap and query count |

The nested comparison caps candidate attempts at 6,000 per target round, with zero additional measurements; realized counts vary (per six-seed campaign: flat search 35,586; decomposition 36,000; reuse 35,946; combined 36,000). The source mapping predictions were 384/384 and the source flat arithmetic predictions 576/576 over the two campaigns. These source results are not independent of the authored target families. No equal-compute superiority or broad cross-domain transfer is established. The one-query supplied-pool experiment intentionally contains a rare sign-discriminating observation. Its result does not generalize to all experiment-selection problems.

Generated-probe diagnostics use five fitting rows and no supplied labeled pool. The proposer constructs its own hypothetical input scope and asks for a measurement; the experiment harness returns a label. Random chooses from the same generated input pool, and no-new-label uses only the original observations. The two query arms have the same label count, but guided selection requires extra candidate search. The audit and scoring partitions exclude all generated inputs. Each row below has 288 final predictions across both six-seed campaigns.

| Generated-probe family | Guided correct / wrong / abstained | Random correct / wrong / abstained | No new label correct / wrong / abstained |
|---|---:|---:|---:|
| Absolute value | 288 / 0 / 0 | 48 / 0 / 240 | 0 / 0 / 288 |
| Filter zero | 0 / 0 / 288 | 48 / 0 / 240 | 0 / 0 / 288 |

The guided filter-zero arm repeatedly chose negative inputs, not a zero-containing observation that would expose the relevant rule. This is a substantive weakness, not a failure of the scoring harness. A separate six-seed follow-up (known development failure) allowed three successive generated requests, using the measured result to form the next proposal. Both guided and random policies abstained on all 192 held-out predictions at each of the one-, two- and three-measurement checkpoints. The policies were not given audit feedback while selecting the probes. More observations did not fix this problem. A stronger representation of hypothesis diversity, targeted boundary conditions and counterexamples remains needed. A stateful sequence learner capable of synthesizing general output-generating recurrences is also an unresolved bridge, rather than adding a prefix-sum task-specific answer.

Reproduction:

```text
python -m ix_zero.structural_experiment --mode all --seed 681100 --trials 6 --output primary.json
python -m ix_zero.structural_experiment --mode all --seed 682100 --trials 6 --output confirmation.json
python -m ix_zero.structural_probes_experiment --seed 683100 --trials 6 --output probes-primary.json
python -m ix_zero.structural_probes_experiment --seed 684100 --trials 6 --output probes-confirmation.json
python tools/structural_iterated_probes.py --seed 685100 --trials 6 --output iterated-probes.json
python -m unittest discover -s tests -v
python tools/verify_release.py
```

Write replay results to new files, not over archived evidence. Frozen 50-task ARC-AGI evaluation remains blocked by corpus retrieval; the retained runner is available. Native Julia/Ada donor collaboration, actual DreamCoder and PushGP comparisons, live web research and independent broad AGI evaluation remain open. No new external score or full donor parity is claimed.

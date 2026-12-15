# Executable representation growth and inventive autonomy — IX-Zero 6.0.0

This continuation of the unpublished v6.0.0 candidate implements a new native mixed symbolic/numerical synthesis mechanism. It is an experiment in extending the learner's own vocabulary, not a claim of unrestricted intelligence. The earlier v6.0.0 experiments and 30-objective ledger remain historical evidence. The package version and release-specific component license remain 6.0.0. No remote model or arbitrary Python execution is involved.

## Why this mechanism exists

The old coupled learner's numerical and symbolic channels relied on authored candidate rule trees. A simple hidden conditional state transition produced only 57 correct, 7 wrong and 320 abstentions in the two archived active-inquiry campaigns (384 final predictions); the seeded-random arm produced 37 correct, 7 wrong and 340 abstentions. Comparing errors alone ignores coverage. A predictor that abstains on most cases cannot be declared superior to one that answers every case by counting errors alone. The earlier informal ChatGPT comparison was exposed to multiple seeds and scoring feedback; it is not an independent or matched evaluation and is not used as release evidence.

The new research question is whether a learner can construct a joint representation from observed behavior, discover relations between channels, and use the learned representation as a building block on future tasks. Existing cognitive mechanisms remain intact. The new path is additive rather than a claim that a single new mechanism replaces all existing reasoning.

## Implementation

`ix_zero/representation_growth.py` generates mixed scalar tuple expressions and predicates, computes their semantics on exposed unlabeled inputs, and synthesizes shared conditional programs for all output fields. Its primitive operations, types and general interpreter are authored. Candidate numeric constants include small seeds and observed input-range statistics; symbolic constants come from observed inputs and fitting labels. A conditional tree can make a latent relationship between two input fields relevant to multiple output channels without receiving a task-specific rule. Candidate programs are ranked by training error and structural cost. Exact fitting alternatives with different predictions are retained within a finite beam, allowing disagreement-based query selection. Novelty is secondary when candidate disagreement is low. A newly observed category can trigger another representation bank construction. The selection is frozen before audit outcomes are consumed. The learner does not replace a failed candidate using audit labels.

A validated joint program becomes a callable production in the expression language. A later task searches type-compatible argument permutations and output projections; calls can be composed with other learned or primitive operations. No named reference program or manually chosen argument binding is provided. The caller supplies examples, not the generated syntax. An acquired production retains an evidence-linked identifier and dependencies. Contradiction invalidates the corresponding production and transitively withdraws downstream models. Checkpoint replay rebuilds the same representations, learning journal and dependency state. The structural Mirror reports unresolved research requests from the new mechanism. A failed or contradicted candidate requests new evidence or a larger search; it cannot alter the evaluator or its own evidence requirements.

The vocabulary is extensible **within** a finite computational substrate. The model handles flat mixed integer/string tuples of up to eight fields; variable-length/nested ontologies, arbitrary source comprehension, arbitrary new language semantics, and open-ended architecture construction are not demonstrated. Configurable expression sizes 1/3/5/7/9, up to 50,000 expression attempts per bank, up to 50,000 predicate attempts, a conditional depth up to two, beam up to 16, up to 32 measured pool queries and a finite 32-model library bound resource consumption. Learned calls have bounded dependency depth. Expression-attempt caps do not bound all candidate evaluation work or equalize elapsed computation. Search and observational signature deduplication are incomplete; they can discard hypotheses that differ outside the observed inputs. Ranking and the finite beam can select an incorrect extrapolation even when the audit passes. This is not a universal representation-invention algorithm, nor evidence that removing cognitive restrictions guarantees AGI.

## Machine interface

The additive `ResearchWorkspace` commands are `representation_inquire`, `representation_predict`, `representation_inventory`, and `representation_challenge`. With a mixed scalar tuple-to-tuple observation packet, `task` selects the new learner when audit sources and provenance are supplied and no explicit legacy domain is requested. Old commands remain unchanged. Checkpoint schema 6 includes the new memory; schemas 1–5 are still accepted and verified using their original fingerprint fields. Package release version is still 6.0.0.

Example use from Python (illustrative observations, not a claimed successful experiment):

```python
from ix_zero.research_workspace import ResearchWorkspace
w = ResearchWorkspace()
report = w.execute({
    'command': 'representation_inquire', 'key': 'candidate',
    'train': [[[0, 1], [1]], [[1, 2], [3]], [[2, 3], [5]]],
    'pool': [[[3, 4], [7]], [[4, 5], [9]]],
    'audit_sources': {
        'instrument-a': [[[5, 6], [11]], [[6, 7], [13]], [[7, 8], [15]]],
        'instrument-b': [[[5, 6], [11]], [[6, 7], [13]], [[7, 8], [15]]],
    },
    'provenance': {'instrument-a': ['declared-a'], 'instrument-b': ['declared-b']},
    'query_budget': 2,
})
print(report['promoted'], report['reason'])
print(w.execute({'command': 'representation_predict', 'key': 'candidate', 'input': [8, 9]}))
```

The two instrument names in the example are not evidence of true independence. Promotion requires disjoint declared roots and unanimous matching audit outputs; the external measurement provider must establish the actual provenance. The implementation does not solve dishonest or common-mode evidence. Audit contradiction is a failure, not an invitation to silently select another candidate using the same audit labels. A challenge is a new observation; a contradicted key is withdrawn and a new learning episode must have a new key.

## Experimental protocol

`ix_zero/representation_growth_experiment.py` contains label-separated diagnostics. `replay` uses the exact previous gate-family seeds and numeric/tag partitions; unique entity identifiers are removed by the adapter and both old/new engines already have role-relative task inputs. It is development replay, not unseen generalization, because the gate task and its failures were known before designing this continuation. Both one-observation and eight-observation active and seeded-random arms are evaluated. The expanded arm allows twenty queries (all pool labels), which is explicitly additional training information, not a fair comparison with the old one-query learner. No final labels are supplied to the learner. Duplicate simulated audits are two declared roots but only one distinct set of generated labels, and do not establish actual independent observers. Training, pool and audit inputs must be disjoint; test inputs are outside those sets. The new mechanism has access to the unlabeled audit input scope when constructing signatures, as do several prior mechanisms. The experimental harness, not the learner, scores final predictions. Compute budgets differ from the previous coupled mechanism, and no claim of equal-compute superiority is made.

`fresh` uses other previously documented transition families (threshold and reset) with a larger modulus and new seeds. `other` uses a newly authored mixed-output problem with changed numeric ranges. `transfer` learns a conditional numerical program from observations, then solves a new task requiring a permuted binding and composition with a third argument. The no-reuse arm uses the same target expression/predicate caps and query budget, but prior source learning is an additional cost. The source and target families were designed to probe this mechanism, not randomly selected from all possible tasks. Independent third-party benchmark evaluation remains open.

Reproduction from the repository root:

```text
python -m ix_zero.representation_growth_experiment --mode replay --seed 620100 --trials 12
python -m ix_zero.representation_growth_experiment --mode replay --seed 621100 --trials 12
python -m ix_zero.representation_growth_experiment --mode expanded --seed 620100 --trials 6
python -m ix_zero.representation_growth_experiment --mode fresh --seed 660700 --trials 6
python -m ix_zero.representation_growth_experiment --mode transfer --seed 660800 --trials 8
python -m ix_zero.representation_growth_experiment --mode other --seed 660900 --trials 6
python -m unittest discover -s tests -v
```

The solver and adapter hashes were recorded before the full campaigns. Development smoke experiments preceded this freeze. The old gate problem is not blind. Reports include actual candidate syntax, query choices, audit votes and withheld predictions, including incorrect outputs and abstentions. The complete retained v6 archive results are not replaced. See `results/v6_growth/` for raw evidence and the final verification record.

## Observed results

| Diagnostic | Correct | Wrong | Abstained | Notes |
|---|---:|---:|---:|---|
| Retained earlier v6 active gate | 57 | 7 | 320 | 24 one-query trials; known development cases |
| New joint synthesis, one active query | 104 | 24 | 256 | Same numeric/tag partitions as earlier gate |
| New joint synthesis, one seeded-random query | 102 | 26 | 256 | Same new learner and label budget |
| New joint synthesis, eight active queries | 256 | 16 | 112 | More observed labels than earlier v6 |
| New joint synthesis, eight seeded-random queries | 173 | 35 | 176 | Matched new learner and label budget |
| Twenty active queries, six prior seeds | 71 | 9 | 16 | 96 final predictions; all pool labels acquired |
| Fresh threshold, modulus 7 | 288 | 0 | 0 | Six trials; previously documented family |
| Fresh reset, modulus 7 | 288 | 0 | 0 | Six trials; previously documented family |
| Learned conditional source program, shifted inputs | 576 | 0 | 0 | Eight trials, source held-out cases |
| Composed target with learned production | 512 | 0 | 0 | Eight fresh seeds; all used source dependency |
| Same target without learned production | 0 | 0 | 512 | Same target caps, additional source cost in reuse arm |

The one-query joint learner answers more but makes more errors than the old learner. Eight active queries outperform eight random queries on these cases, while twenty queries on six selected seeds still leave errors. These are meaningful negative results: representation flexibility and additional observations do not eliminate wrong model promotion. A stronger next bridge is uncertainty calibrated on unknown families, discovery of abstract features that preserve causal structure and a genuinely independent source/test protocol. Eight of eight transfer source models generalized to the tested shifted ranges, and all eight dependent target models were withdrawn on the injected source contradiction. The injected contradiction is a deliberately artificial failure control, not evidence the original source law was false.

The initial complete regression suite caught an adapter argument mismatch in `representation_challenge`. The failure is retained in `results/v6_growth/ci-unit-initial-failure.log` and `ci-initial-summary.json`. The fix only maps the public `input` field to the method's positional argument; the synthesis algorithm, Mirror and experimental harness hashes did not change. The final adapter hash is separately recorded in `solver-after-adapter-fix.sha256`. The subsequent full local verification is recorded in the release report.

## Supplemental search-cost limitations

The six-trial mixed allocation campaign (`other`) and the three-trial larger parameterized curriculum (`tools/representation_curriculum.py`) were started but manually stopped at the practical execution budget of this research session. Neither emitted a completed campaign result. No score is asserted for either. Their exact commands and process times are retained in `other-resource-stop.log` and `curriculum-resource-stop.log`; the scripts remain reproducible research proposals, not completed demonstrations. This is a material computational limitation: larger fitting partitions, wider predicate spaces and more query rounds can become expensive in the current implementation. Efficient search, semantics-preserving hypothesis compression, explicit work budgeting beyond raw expression attempts, and calibrated ambiguity handling are outstanding bridges. The two-seed transfer smoke experiment was independently repeated and its JSON was byte-identical; the final full local workflow also passed. The core solver was unchanged between the completed campaigns and final tests.

# IX-Zero v9.0.0: bounded cognitive development

## Design

The native v8.0.0 runtime is preserved. The additional `cognitive_v9` module uses its bounded structural interpreter and native candidate-generation views. The separate, opt-in `development_v9` path implements a controlled research session; it is not installed as a default predictor or external-action agent.

1. Declare a finite input domain, an authorized probe subset, trusted host source inventory, a total-function contract and a work grant.
2. Generate finite candidate terms independently of target labels. Evaluate them over the declared unlabeled domain. Record partial terms separately from actual refutations; mark an incomplete search as unsearched, not a proof of absence.
3. Append immutable, chained observation receipts with source, correlation group, calibration declaration, epoch and acquisition phase. A denial carries no label. A duplicated uncalibrated source cannot authorize a physical forecast. A conflicting calibrated receipt quarantines the epoch; the learner cannot infer that a change occurred instead of noise. Reopening an epoch requires the caller's explicit instruction.
4. Rank permitted measurements by the split in behavior of viable candidates, not syntactic popularity. Eliminate candidates only when a calibrated measurement contradicts them. Prediction agreement is conditional on the bounded catalog, supplied source policy and declared domain; no host action is authorized. Fresh, frozen audit inputs test previous unanimous predictions without treating a changed answer as a passed prediction.
5. Expand the bounded language and recheck the original evidence, preserving refuted and still-compatible candidates. This can recover missing representations or revoke earlier conditional agreement. Expansion uses authored primitives, not newly invented cognitive operators.
6. Fold a canonical snapshot into a size-limited lossless local archive with a digest. Replay reconstructs candidate and receipt state with an explicitly resupplied host calibration policy. Hashes are integrity checks, not independent observer authentication. Stored proposals are checked against target evidence; recall never grants authority. A bounded local data worklist invalidates dependent snapshots without code execution or replication. There is no background process, network propagation, executable persistence, self-modification, or external AI call in the v9 extension.
7. A local scheduler selects between caller-supplied tasks based on observed access and stagnation or a round-robin control. A learned preference can select among authored observation policies using observed refutations. This is not autonomous goal creation, discovery of a self/world ontology, or invention of a new learning algorithm.

## Run the library

```python
from ix_zero.cognitive_v9 import CognitiveInquiry, Source

# Calibration is supplied by the host; the learner has not established it.
learner = CognitiveInquiry(range(-3, 7), [Source('cal', 'independent', True)], wide=False)
for x in (-3, -2, -1, 0, 1, 2, 3):
    learner.observe('cal', x, 2*x)
learner.freeze([4, 5])
learner.observe('cal', 4, 8, phase='audit')
learner.observe('cal', 5, 10, phase='audit')
print(learner.forecast(6))
print(learner.report())
```

Run the campaign with `python -m ix_zero.development_v9 --trials 2 --check --out .ixzero-v9-replay.json`. Independently rescore the explicit test laws, receipt chains, inventories and permissions with `python tools/verify_v9_evidence.py .ixzero-v9-replay.json`. This latter tool does not independently derive all model computations; a clean campaign rerun verifies those. The fixture generator is project-authored; held-out input values (but not labels) are known to the new learner. Forecasts are conditional finite-domain results. The native control runs actual native transfer search using the same calibrated development receipts, capped at 24,000 work units; it is not a full native promotion pipeline or an equal-compute comparison. Other new arms have the same nominal work ceiling, not necessarily equal actual work. The host provides independent calibration as an experimental assumption; uncalibrated and deliberately misdeclared sensor controls test the distinction. Counts are work proxies, not wall time.

The original v8 mechanisms retain their established test interfaces and signed audit gates. No old predictor is replaced by an unaudited v9 predictor.

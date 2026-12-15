# Continuous semantic revision: research record

The original structured semantic engine invalidated a complete verb on any contradiction, required a new lexeme to relearn, and could not express multiplication in its semantic transition grammar. This extension investigates whether component-level knowledge can be retained and revised without renaming the action. It also asks whether complementary numerical and guarded representations can be learned from observation, with a common evidence protocol.

## Mechanisms

- Individual audited role/attribute expressions have stable identities, derivation provenance, and explicit dependencies. A contradiction withdraws contradicted components and their dependent records, not every compatible part of the model. Retained components must pass a fresh audit before complete current-epoch prediction.
- Monitoring revisits boundary sentinels and proposes joint perturbations; exploratory selection alternates disagreement with novelty rather than ceasing when available hypotheses agree. Monitoring is host-scheduled, not continuous autonomous background operation.
- The learner generates symbolic alternatives, exact affine/quadratic basis functions and rational coefficients, and can repair a prior law by synthesizing a bounded conjunction of learned integer thresholds and replacement expressions. Representation families are authored, not unrestricted inventions. Finite disagreement-driven search can miss hypotheses; work grants can be exhausted.
- The learner distinguishes draft, partial, audited and contradicted knowledge; learned programs execute directly on new inputs without resynthesis. Exact coefficient identity normalization can prove limited conservation identities *of the model*, not the real world. Checkpoint replay retains evidence across sessions and requires the original trust configuration.

## Executed comparison

Primary: seed 764930, two fixtures per family, 20 worlds, 48 heldout cases per world. Confirmation: seed 888470, one fixture per family, ten more worlds. Six arms share the same heldout cases. Each continuous arm uses eight initial examples, 16 initial development probes, a 12-case initial audit, six monitoring probes and up to 24 revision probes plus a 16-case revision audit. For this campaign the continuous arms use all allocated development queries when they revise. Audit outcomes are only read after freeze. Two registered signatures are simulated from one reference environment; real observer independence is not established. Reference worlds and families were authored for the study. Original controls are not matched for search work, initial learning, or audit protocol.

| Arm | Primary correct / wrong / abstain | Confirmation correct / wrong / abstain | Combined correct / wrong / abstain |
|---|---:|---:|---:|
| Continuous | 720 / 0 / 240 | 384 / 0 / 96 | 1,104 / 0 / 336 |
| Without polynomial search | 528 / 0 / 432 | 288 / 0 / 192 | 816 / 0 / 624 |
| Without guarded repair | 672 / 0 / 288 | 336 / 0 / 144 | 1,008 / 0 / 432 |
| Without prior ranking/cross-lexeme reuse | 720 / 0 / 240 | 384 / 0 / 96 | 1,104 / 0 / 336 |
| Older from-scratch refit, two fresh examples | 423 / 9 / 528 | 233 / 7 / 240 | 656 / 16 / 768 |
| Older refit given the same monitor observations | 0 / 0 / 960 | 0 / 0 / 480 | 0 / 0 / 1,440 |

The matched-monitor old control receives extreme/sentinel observations, which its single-coordinate probe generator cannot always disambiguate; it is not evidence of universally worse prior capabilities. The continuous learner used 1,056 development queries (480 initial plus 576 revision), 180 monitoring observations, and 53,206,907 candidate-work proxy units; the no-prior-preference arm used 53,194,757 units. Therefore these experiments do not establish an inquiry-efficiency advantage from reuse. Polynomial search contributes 288 exact predictions on the two numerical families at the same query count but additional computation. Guarded repair contributes 96 predictions on the rare-change family; one of three rare-change environments remains unresolved. All three nonlocal and all three unsupported bitwise environments abstain; their unsupported representation classes remain missing. A stable unchanged law was retained in all three unchanged worlds. The 24 started revisions retained 69 original component identities after audit. Monitoring found the authored changes in all 27 changed worlds (including three representation-gap stops), but this is not an estimate of real-world change-detection sensitivity.

All 30 worlds each contribute 48 heldout predictions per arm (8,640 scored arm predictions, repeated across arms). The primary output was reproduced byte-for-byte against the updated engine. The original Unfamiliar World test is a historical regression, not a new blind task: 144/144 initial predictions; after the secret subtraction change and before fresh evidence 1 correct, 47 incorrect; six learner-generated monitoring measurements started a same-name revision with three retained components; 48 abstentions after detection; after 24 revision probes and the historical audit, 48/48 recovered under `tal` (not `tal2`). Both independently checked goals achieved. The old English query remains unsupported; no change to that parser is claimed.

## Limitations and unresolved research

- The new interface is not yet unified with every existing reasoning engine or the automatic task dispatcher. The historical API is deliberately preserved, including its earlier limitations.
- Monitoring is scheduled by the host. The learner proposes interventions within granted structured environments; it does not autonomously establish permission, access arbitrary web/desktop environments or schedule its own long-term investigations.
- Dependency propagation is tested for genuinely reused guarded expressions. Broad semantic dependency discovery, autonomous representation-class invention, unrestricted self-modification, open language understanding, stochastic/continuous world modeling, and external ARC improvement remain unproven.
- Candidate spaces can be underdetermined, noisy or outside the representation. A frozen audit can agree with a false law; correlated observers are not guaranteed independent, and an environment can change between observations. Unknown effects and out-of-domain magnitudes are not resolved by finite agreement. The bounded guard grammar does not solve arbitrary piecewise functions.
- Exact rational coefficients prove symbolic identities of models, not their empirical premises. There is no general theorem prover or proof of AGI.
- No external code, models or dependencies were added in this extension. Existing separately licensed components are retained unchanged.

Raw evidence and hashes: `results/v7_continuous/`. See [interface](CONTINUOUS_SEMANTICS.md) and [release verification](RELEASE_VALIDATION.md). The public version remains 7.0.0.

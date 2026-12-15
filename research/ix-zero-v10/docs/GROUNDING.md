# Predictive semantic grounding and representation discovery

## Scope

This additive v7.0 path investigates how IX-Zero can construct an executable representation of an unfamiliar environment before reasoning about a goal. It does not replace the earlier scalar, structural, semantic, grid, or research learners. `GroundingEpisode` retains the original prefix-expanding strategy; `RefinedGroundingEpisode` adds localized counterexample refinement with prefix fallback. The CLI defaults to the latter, with explicit selection of either strategy. The hypothesis class is an authored deterministic finite-state model with observable outputs, not an invented general ontology or interpreter.

The host supplies only an episode identity, an authorized inventory of opaque action tokens, a resettable measurement interface and resource grants. The learner is not told the number or names of hidden states, the transition graph, object identity, coordinates, state variables, the meaning of observations or the correct answer. Each measurement returns the observation at reset and one observation after every action. Observations are bounded structured values (integers, strings, nested sequences), validated by the existing structural runtime. The environment must be sufficiently deterministic and resettable; contradictory measurements stop the episode. Failure to observe a contradiction is not proof of determinism. A stochastic, unbounded, continuous or non-resettable world requires other model classes.

## Learning before solving

1. Start with only an empty access prefix and empty future test. Compare histories by their predicted observable outcomes after candidate experiments.
2. Close the observation table by adding a reachable prefix when an action produces a previously unseen predictive signature. Refine the signatures whenever apparently equivalent histories have different future consequences. Generate distinguishing suffixes rather than receive hidden state labels.
3. Construct a finite executable graph over these discovered predictive classes. Check it against all measured development traces and generate additional probes under the host's grant. Development challenges are not an equivalence oracle.
4. The original strategy adds all prefixes of a failed probe. The refined strategy localizes the first disagreement, tests suffixes from learned state representatives, and extends the observation table with a distinguishing test if feasible. It falls back to prefix expansion when localization is unavailable. This is an alternative refinement mechanism, not a universal improvement.
5. Freeze the candidate and the development record. Obtain fresh signed audit trajectories from registered, disjoint trust roots. A contradicted behavior (canonicalized independently of state numbering) cannot be promoted by repeating audits against it; the learner must investigate alternatives. Audit trajectories are not development labels. The model remains unpromoted on resource exhaustion, contradiction or missing evidence.
6. Construct scoped behavioral concepts from predicted experiment outcomes. An individual word hypothesis can be learned from positive and negative demonstrations. The learner composes candidate experiments within a separate grant, groups equivalent meanings, generates questions that distinguish remaining meanings, and abstains when a meaning is not resolved and audited.
7. Plan on the audited model toward a concept, with a host-supplied goal and resource grant. The planner does not execute the plan. A fresh monitor measurement can withdraw the world model and dependent lexical bindings. A new episode can reuse previous test suffixes as hypotheses, not retain contradicted facts.

State labels are predictive equivalence classes. They need not correspond one-to-one to physical states: two inaccessible or observationally indistinguishable states cannot be identified merely because an evaluator knows they exist. The evaluator can test equivalence and minimality on its own finite synthetic world; the learner cannot access those internals.

`GroundingEpisode.synthesize_transition` also passes a learned state-transition table to the existing native adaptive program synthesizer. Any resulting executable terms are **derived hypotheses**, never independently observed facts or automatically promoted programs. This is a limited connection between native reasoning mechanisms, not a complete unification of their knowledge stores.

## Resource and authority boundaries

`Grant(queries, actions, work, horizon)` meters measurement calls, experimental action count, selected search-work operations and maximum experiment length. These are configurable host resources, not fixed cognitive limits or a wall-clock/FLOP guarantee; the interface does not bound all interpreter allocation or Python execution time. An exhausted episode retains development observations for a subsequent authorized grant. Lexical composition and planning use their own work and horizon grants. The learner may choose experiment sequences but may not change the authorized action set, reset policy, evaluator, observer credentials or external authorization.

The existing `Authority` validates HMAC receipts against a host-held source registry and registered roots. Two disjoint registered roots are required. Shared root assignments, invalid signatures and nonfresh audit inputs are rejected. A dishonest registry or colluding observers can still manufacture false agreement. The Python interface is not a security isolation boundary against untrusted code in the same process. Use separate trusted host/observer processes and appropriate sandboxing for real deployment. In the supplied authored campaigns both simulated signers share the same fixture truth; they demonstrate the protocol, not independent measurement.

Audit receipt values use the prior structural-data domain (including sequence length and total-node limits); choose audit trajectory sizes within that domain. Scope fingerprints are integrity records, not guarantees of semantic truth.

## Python interface

The following small **synthetic** example demonstrates learning an unknown transition graph, then promotion and planning. The learner only calls `observe`; the environment definition is outside the learner. Fixture credentials below are for the example only, not deployment keys. The example uses one simulator for both signed sources and does not demonstrate actual independence.

```python
from secrets import token_bytes
from ix_zero.adaptive import Authority, sign_measurements
from ix_zero.predictive_grounding import Grant, ConceptLexicon
from ix_zero.grounding_refinement import RefinedGroundingEpisode

A = ('vex', 'nup')
def observe(actions):
    s = 0
    output = ('tal', 'tal', 'zim', 'zim')
    transitions = ((1, 0), (2, 1), (3, 0), (0, 2))
    trace = [output[s]]
    for a in actions:
        s = transitions[s][A.index(a)]
        trace.append(output[s])
    return trace

e = RefinedGroundingEpisode('opaque-world', A, seed=7, probes=48)
result = e.learn(observe, Grant(2500, 50000, 500000, 28))
assert result['status'] == 'candidate'
assert e.predict(('vex',)) is None  # not yet promoted
keys = {k: token_bytes(32) for k in ('a', 'b')}
authority = Authority({k: (v, ['fixture-' + k]) for k, v in keys.items()})
scope = e.freeze()
# Longer fresh traces, disjoint from all development queries in this example.
audit_rows = [(('vex',)*n, observe(('vex',)*n)) for n in (30, 31, 32)]
receipts = [sign_measurements(k, v, scope, audit_rows) for k, v in keys.items()]
assert e.audit(authority, receipts)['promoted']
concept = next(k for k, v in e.concepts().items()
               if any(d['experiment'] == () and d['outcome'] == 'zim'
                      for d in v['definitions']))
plan = e.plan((), concept, max_steps=8, work=1000)
assert observe(plan['actions'])[-1] == 'zim'
```

A `ConceptLexicon(e)` supports `fit(token, [(history, bool_label), ...])`, `expand(token, max_depth=..., work=...)`, `propose(token, max_steps=..., work=...)`, `freeze(token)`, and `audit(token, authority, receipts)`. The word audit labels are integers `0` and `1`, and must cover fresh histories. `predict` and `plan` abstain before audit or after source-model withdrawal; planning also requires a unique extensional meaning. `draft_predict` is explicitly a provisional research operation, not an approved lexical prediction.

`monitor(history, observe, Grant(...))` makes a fresh measurement against the promoted model. On detected change, `restart(seed=...)` returns a new unpromoted episode of the same strategy, retaining only prior test suffixes as proposals. `transition_examples` and `synthesize_transition` expose model-derived data to further reasoning. Repeated calls to `learn` after an exhausted grant resume the in-memory investigation. Automatic trusted checkpoint reload for the new subsystem is not yet implemented; a ledger export is an evidence record, not a credential or an automatically promotable knowledge store.

## JSON-lines host protocol

Run `python -m ix_zero.grounding_cli --help` or the installed `ix-zero-grounding` entry point. The optional `--authority <registry.json>` argument uses the same host-only JSON registry format as [the adaptive interface](ADAPTIVE.md). Without a registry, exploration is available but promotion is not.

A host sends a command object per line, for example:

```json
{"command":"begin","key":"world-1","actions":["vex","nup"],"strategy":"refined","seed":7}
{"command":"learn","grant":{"queries":2500,"actions":50000,"work":500000,"horizon":28}}
```

During `learn`, the process emits `{"event":"experiment_request","reset_required":true,"actions":[...]}`. The host resets its authorized environment, executes only the permitted action sequence, and sends `{"observations":[...]}` with the initial observation and every subsequent observation. It can refuse by replying with `{"deny":true}`; this stops exploration without inventing a measurement. Commands return `{"event":"result","result":...}` or an explicit error. The host is responsible for any external adapter; the CLI does not invoke a shell, browser, desktop, or physical device.

Available commands: `begin`, `learn`, `report`, `freeze`, `audit` (with `receipts`), `predict` (with `history`), `concepts`, `plan` (with `history`, `concept`, `max_steps`, `work`), `compress` (with `action`, `grant`), `monitor` (with `experiment`, `grant`), `restart`, `ledger`, `save_ledger` (with a new `path`), and the corresponding `word_fit`, `word_expand`, `word_query`, `word_freeze`, `word_audit`, `word_predict`, `word_plan` commands. The word commands take `token` plus their Python-interface arguments. The host explicitly selects a new episode with `begin`; the prior episode is retained in the session ledger. Ledger export uses exclusive creation and does not silently overwrite a file.

## Reproduction

Run from the repository root with Python 3.11 or later. Use **new output filenames** (the campaign runners refuse overwrite):

```sh
python tools/grounding_campaign.py --seed 781100 --trials 4 --held-count 100 --out .ixzero-grounding-primary.json --check
python tools/grounding_campaign.py --seed 782100 --trials 4 --held-count 100 --out .ixzero-grounding-confirmation.json --check
python tools/grounding_refinement_campaign.py --seed 801100 --trials 4 --held-count 100 --out .ixzero-grounding-refinement.json --check
python tools/verify_grounding_evidence.py
python tools/verify_v7_evidence.py
python tools/verify_release.py
```

The grounding verifier checks all pre-grounding v7 file hashes (using preserved exact originals of changed files), the frozen source fingerprints and a complete deterministic replay of all three scored campaigns, without writing to the repository. The frozen ARC runner fingerprints every Python source file. To repeat the exact earlier v7 ARC sample with its original source inventory, reconstruct the pre-grounding tree rather than changing the old selection record:

```sh
python tools/reconstruct_pre_grounding.py --out ../IX-Zero-v7-pre-grounding
```

The previous candidate and its research are not superseded by an altered historical result. See [grounding research](RESEARCH_V7_GROUNDING.md) for the measured findings and remaining requirements.

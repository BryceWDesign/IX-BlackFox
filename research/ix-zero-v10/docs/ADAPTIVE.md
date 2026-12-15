# Adaptive cognition interface

The v7 path is additive: earlier learners and CLI interfaces remain available. `ix_zero.adaptive` constructs terms in the existing structural interpreter and two added bounded recurrence/history forms. It searches expression composition, sequence filters, scan transitions, factored outputs and the prior structural search. It does not generate arbitrary Python or invent an interpreter from scratch. A metered search records actual candidate-input evaluations; this is not an instruction, wall-time or memory equivalence measure. Resource limits are host configurable. Interpreter fuel and finite search productions still limit expressivity.

## Running an episode

`python -m ix_zero.adaptive_cli --authority <host-registry.json>` accepts JSON lines on standard input. For a real deployment keep observer credentials outside the repository and learner's trust boundary. The registry maps each known observer ID to an object containing `key_hex` (a secret HMAC key) and `roots` (known provenance roots). Source identities, shared-root relationships, experimental safety and independent measurement design are host responsibilities. Two signed receipts do not prove two honest observers; this interface is not a security sandbox against arbitrary Python code with process access.

The Python interface is the easiest way to exercise a full episode, including signing fresh observations. This example is a synthetic fixture, not independent source evidence:

```python
from secrets import token_bytes
from ix_zero.adaptive import Authority, sign_measurements
from ix_zero.adaptive_workspace import AdaptiveWorkspace

keys = {name: token_bytes(32) for name in ('a', 'b')}
authority = Authority({name: (key, ['fixture-' + name])
                       for name, key in keys.items()})
w = AdaptiveWorkspace(authority)
w.execute({'command': 'begin', 'key': 'increment',
           'train': [(1, 2), (2, 3), (3, 4)]})
w.execute({'command': 'search', 'key': 'increment', 'grant': 10000,
           'methods': ['expression']})
scope = w.execute({'command': 'freeze', 'key': 'increment'})
rows = [(4, 5), (5, 6), (6, 7)]
receipts = [sign_measurements(name, key, scope, rows)
            for name, key in keys.items()]
audit = w.execute({'command': 'audit', 'key': 'increment', 'receipts': receipts})
assert audit['promoted']
assert w.execute({'command': 'predict', 'model': audit['model_id'],
                  'input': 10})['value'] == 11
```

`begin` takes initial development observations and an optional `reuse` flag. `search` may choose methods automatically or take a host-specified subset (`native`, `expression`, `filter`, `scan`, `factor`). `query` takes a candidate pool or generates mutations when the pool is omitted; it does not itself measure a result. `observe` adds fresh development rows; it cannot recycle consumed audit inputs as development. `freeze` takes an optional component index, allowing partial scoped retention. `audit` takes signed receipts matching the frozen candidate, episode/revision, component, development and library fingerprints. After contradiction, use fresh development observations rather than repeatedly optimizing against the same audit. `diagnose`, `history`, `inventory` expose actual recorded state. `challenge` is a trusted host observation and can withdraw a model and all dependent models. Stale episodes must restart with valid dependencies. This interface must not be exposed to untrusted callers as an authorization boundary.

Use `w.save(path)` and `AdaptiveWorkspace.load(path, authority, expected_head=...)` to persist and replay the journal. The CLI provides a `save` command and `--load`, `--expected-head` options. Keep the expected digest separately for rollback detection; the checkpoint is not a signed proof of truth. Replay consumes actual search resources. Host limits on journal bytes and per-command evaluations are not a guarantee against all resource abuse.

## Reproduce

Run from the v7 repository root. Use separate output files, never overwrite shipped evidence. On Windows use PowerShell-compatible paths and the same Python arguments.

```sh
python tools/adaptive_campaign.py --arm adaptive --seed 731001 --output .ixzero-adaptive-primary.json
python tools/adaptive_campaign.py --arm adaptive --seed 732001 --output .ixzero-adaptive-confirmation.json
python tools/adaptive_campaign.py --arm v6 --source /path/to/exact/v6 --seed 731001 --output .ixzero-v6-primary.json
python tools/adaptive_campaign.py --arm v6 --source /path/to/exact/v6 --seed 732001 --output .ixzero-v6-confirmation.json
python tools/verify_v7_evidence.py
```

See `python tools/v6_flat_control.py --help`, `python tools/frozen_portfolio.py --help`, and `python tools/equilibrium_probe.py --help` for supplemental runs. The ARC corpus is bundled for evidence and may be extracted separately by the host. Use an unchanged v6 source tree for the original reviewer replay. For v7 portfolio reproduction use the exact prior selection files, including the aborted pre-freeze selection, as `--prior` inputs; the frozen seed is 730072 and count 30. Do not use the same sample to optimize the solver and then present it as a new held-out result.

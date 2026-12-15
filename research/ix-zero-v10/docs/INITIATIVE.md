# Objective-first initiative

A bounded extension of the developmental workspace. Supplied solutions are candidate plans, not the set of permitted reasoning outcomes. An observable objective, acquired model, authorization boundary and genuine constraints remain distinct. The workspace can ask for the actual objective, evaluate offered action sequences, construct alternatives and identify unresolved prerequisites. It does not make arbitrary claims of impossibility or execute external effects.

## Host interface

The existing `python -m ix_zero.development_cli` (installed `ix-zero-development`) uses `CognitiveWorkspace`, which extends `InitiativeWorkspace` and the unchanged historical `DevelopmentWorkspace`. The optional structural inquiry commands are documented in [experience-derived structural inquiry](TRANSFER_INQUIRY.md). Existing commands and checkpoint replay remain available. The additional requests are journaled and replayed without contacting the environment. The caller still sets grants, supplies an authorized observation interface and controls any real action execution.

After learning and auditing a predictive model, an example objective request is:

```json
{"command":"objective","observation":"start","goal_observation":"goal","choices":{"A":["one"],"B":["two"],"C":["three"]},"forbidden_actions":[],"forbidden_observations":["unsafe"],"grant":{"horizon":5,"work":100000}}
```

Names must be valid acquired action and observation tokens in the current model. `choices` is optional. The evaluator considers all possible learned states consistent with the starting observation. It rejects choices that violate hard constraints, cannot guarantee the goal, use unknown actions or exceed the horizon. Unknown actions are unverified rather than proven impossible. A valid offered sequence can be retained; the existing contingent policy planner can construct a shorter alternative or solve a problem for which no offered sequence works. Hard forbidden actions are excluded from planning, and entry into a forbidden observation is an absorbing failure in the planning model. These checks cover model predictions only, not real-world safety. The result distinguishes an offered plan, a constructed alternative, search-budget exhaustion, unknown observations, conflicting constraints and absence of a plan within the declared model/horizon. A proposal is never an automatic external action.

If the outcome has not been specified, include `requested_method` and omit `goal_observation`. The workspace returns a clarification request. With `clarify: true` it can originate an `objective_clarification` measurement whose host response is `{"goal_observation": "..."}`. It does not assume a requested method is the actual objective or infer unrestricted natural-language intent. The host response is recorded; no solution is supplied by this interface. A denial or malformed response leaves the objective unresolved.

An authorized developmental cycle is:

```json
{"command":"initiative_tick","grant":{"queries":4,"actions":128,"work":100000,"horizon":32,"probe_work":4096,"allow_monitor":true,"allow_revision":true,"allow_meaning":true}}
```

A generic tick is not a specific question, action sequence or solution. The scheduler first considers existing developmental inquiries, then queued unknown concepts and grounded-model learning/monitoring. It records a no-eligible-inquiry result and avoids an identical no-progress retry until the diagnosis or grant changes. A monitor chooses a reachable transition with low prior monitoring coverage, using reset-access paths in the acquired model. It excludes sealed audit trajectories and their extensions, and obtains a fresh host-mediated trajectory. If this contradicts a deterministic model, the existing grounding mechanism withdraws it. A subsequent authorized tick opens a new revision, and another can initiate learning; a fresh audit is required before promotion. Monitoring does not prove the absence of rare, inaccessible, stochastic or correlated-observer failures. An externally scheduled tick and grants are required. This is not autonomous open-world goal formation. The action and horizon fields bound grounding trajectories; existing cross-engine language/numeric inquiries retain their own query/work limits, with actual demonstration effects and costs enforced by the host.

An unfamiliar token can become a learning request:

```json
{"command":"interpret","input":[["opaque-word"],[]]}
```

A missing word is registered against the current model and episode generation. With `allow_meaning`, a generic cycle originates a permitted demonstration request, uses a separate single-token `SemanticBridge` to construct candidate meanings, and can request discriminating demonstrations. The host returns an observation trajectory, not a translation. A frozen candidate (`meaning_freeze`, with `token`) needs separately authorized signed receipts (`meaning_audit`, with `token` and `receipts`). The scope is bound to the current grounding episode, generation and token. Earlier sealed audit inputs are excluded; new evidence is not promoted implicitly. A successfully audited token can be applied in a single-token instruction; cross-word composition involving independently acquired tokens needs new evidence and is not inferred. A new grounding generation cannot silently inherit these scoped mappings. The existing multiword bridge is retained unchanged. Arbitrary contextual semantics and independent document comprehension remain open.

A host is responsible for permission, timeouts, resettable simulation boundaries, independent observer registration, resource limits and the decision to execute real-world effects. Restricted resources and benchmark answer keys are not investigational opportunities. Neither a failed test nor a proposed objective grants additional permissions.

## Authored comparison

`results/v8_initiative/protocol.json` freezes 60 seeds across four finite-world families, source identities, a five-action planning horizon and the planning grant. `campaign.json` retains all 60 world tables, requests, measurement journals, signed fixture audits, candidate results and independent-in-code outcome checks. Run `python tools/initiative_campaign.py --check` for exact deterministic replay without rewriting results. The 60 fresh worlds use generated opaque tokens, different transitions, aliased observations, absorbing states and varying hard constraints. All models were learned from authorized reset trajectories rather than supplied transition tables. Separate reference search determines feasibility under the same true transition table and horizon. Every proposed policy is simulated from every actual state consistent with the starting observation. Fixture observer roots are simulated, not independent real-world provenance.

| Family | Worlds | Reachable goals | Menu-only successes | Learned model goal successes | Correct bounded no-plan | Wrong proposals |
|---|---:|---:|---:|---:|---:|---:|
| Directed | 15 | 12 | 4 | 12 | 3 | 0 |
| Corridor | 15 | 11 | 4 | 11 | 4 | 0 |
| Aliased | 15 | 9 | 2 | 9 | 6 | 0 |
| Absorbing | 15 | 6 | 1 | 6 | 9 | 0 |
| Total | 60 | 38 | 11 | 38 | 22 | 0 |

All 60 learned models passed their five-trajectory scoped fixture audits. The learner constructed a successful plan in 27 worlds in which the supplied menu contained no successful sequence. All 38 successful policies achieved the minimum tested worst-case horizon. An oracle-model arm achieved the same 38 goals and 22 correct bounded refusals. The menu-only reference is a restricted control using the true fixture, not a measured score for the entire prior IX-Zero release. The new objective evaluator deliberately reuses the previously implemented contingent planner; these results establish integration and objective-level behavior, not invention of a new planning algorithm or transfer of a self-developed learning method. The initial scored replay was identical after a change binding the single-token audit scope to its episode/generation/token; the first protocol is retained separately in development records. The scored cases were not changed or tuned.

## Research boundaries

- Useful investigative initiative is exercised within an authorized known environment. The architecture cannot yet originate arbitrary intellectual objectives, interpret arbitrary documents or independently develop new tools from open-world data.
- The scheduler and planner are authored mechanisms. Unseen sequences and policies are constructed within their finite representations, not evidence of unrestricted cognitive invention.
- The single-token learner does not extend the grammar of a multiword model automatically. Missing representation classes, persistent strategic deadlocks, noisy observations and arbitrary concept acquisition remain unresolved.
- Correct refusal is not failure; unsupported confidence, unsafe proposals and fabricated observations are. An inability to find a solution under a budget is distinct from proving bounded infeasibility.
- The earlier learned probe valuation did not outperform the strongest cost-aware control and remains opt-in. No learning-method superiority or independent general-intelligence evidence is claimed.

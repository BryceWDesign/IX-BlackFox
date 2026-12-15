# Stage 2: functional embodiment and developmental inquiry

Internal cumulative development handoff; package version remains **9.0.0**. This is an opt-in research layer, not autonomous general intelligence or a deployed agent. The preceding implementations and archived evidence are retained.

## Executable mechanisms

`ix_zero.embodiment_v9.EmbodimentInquiry` receives opaque identifiers for command, context and sensor ports, a finite set of legal trial pairs, a source declaration and an attempt budget. The host supplies the semantics of the two ports, repeatable resets and calibration; it does not supply the roles of the sensor channels or their response tables. The learner enumerates behavior vectors composed of two arbitrary binary partitions and one two-bit truth table. For a four-by-four grid, 4,096 syntactic proposals collapse to 520 distinct response vectors per channel. It refutes inconsistent vectors using calibrated observation receipts and retains all surviving alternatives. Role conclusions and forecasts are withheld when surviving alternatives disagree. They are conditional on the candidate language and source declaration; unanimous agreement is not a guarantee of truth.

- Functional self/world differentiation: matched command changes at fixed context and context changes at fixed command produce witnessed effects. Roles are invariant, action-sensitive, context-sensitive or coupled. An action-sensitive signal could belong to an external actuator; no ownership, consciousness or literal self-boundary is inferred.
- Local capability discovery: success and denial histories are recorded per legal trial pair. A denial consumes an attempt but carries no measurement or universal permission conclusion. Contradictory calibrated measurements block conclusions. All receipts are chained by digest and refutations retain their witness receipt.
- Intervention effects: infer a signed difference between two points from the same surviving response vector, not two independently selected predictions. Disputed effects are withheld.
- Developmental inquiry: bounded random, action-first, context-first, interleaved, adaptive and joint-disagreement strategies. The adaptive rule considers marginal refutation gain and new action witnesses, transitions to context investigation, and can return to command investigation when context exposes unresolved action disagreements. This is an authored scheduling heuristic, not an independently acquired curiosity mechanism. No scheduling outside the caller's synchronous trial loop.
- Changed embodiment: an explicit host epoch change starts a fresh hypothesis bank without inheriting measurement authority. A source episode may suggest only the order of inquiry based on witnessed effects; the target independently acquires its observations.
- Stage 1 bridge: feed actual channel receipts, encoded as finite port positions, into the reflective grammar. The bridge never transfers a conditional role as a ground-truth label and never promotes or authorizes a result. The single bridge example is not evidence of broad interoperability.

No real-world actuation, external inference, external pretrained model, hidden state modification, resource acquisition, persistence, or permission escalation is added. The limits (2–4 actions, 2–4 contexts, 1–8 binary channels, at most 64 attempts) are authored. The finite simulation assumes deterministic reset equivalence; it is not a solution to embodied sequential dynamics, latent confounding or source-trust discovery.

## Matched campaign (eight seeds)

Five authored dynamics (balanced, action-heavy, context-heavy, gated, and outside-grammar) × eight seeded variants × six strategies = 240 calibrated runs. Each receives one common initial observation and seven additional attempts, with identical held-out inputs. Additional 72 runs stress denials, uncalibrated reports, and misdeclared calibration. A separate transfer study includes eight source runs and 72 target runs (24 targets, three strategies each). Two auxiliary demonstrations test the ownership ambiguity and the Stage 1 bridge. These are repeated trials on related authored environments, not 394 independently authored worlds.

Calibrated main campaign (640 output forecasts, 1,280 paired-effect forecasts, 160 role judgments per strategy):

| Strategy | Output correct / wrong / withheld | Effect correct / wrong / withheld | Role correct / wrong / withheld |
|---|---:|---:|---:|
| Random | 222 / 7 / 411 | 480 / 11 / 789 | 45 / 0 / 115 |
| Action-first | 296 / 16 / 328 | 592 / 32 / 656 | 53 / 0 / 107 |
| Context-first | 296 / 16 / 328 | 592 / 32 / 656 | 53 / 0 / 107 |
| Interleaved | 296 / 16 / 328 | 592 / 32 / 656 | 53 / 0 / 107 |
| Adaptive | 193 / 10 / 437 | 426 / 19 / 835 | 44 / 0 / 116 |
| Joint disagreement | 380 / 20 / 240 | 750 / 51 / 479 | 62 / 0 / 98 |

All strategies made zero wrong output and effect forecasts on the four calibrated in-language families. Joint disagreement recovered 294/512 correct outputs and 589/1,024 correct effects in that subset; adaptive recovered 136/512 and 304/1,024. The out-of-language control accounts for every wrong calibrated forecast; retained-model agreement can still be false even with calibrated measurements. More coverage is not necessarily more reliable judgment. The action-first, context-first and interleaved policies had identical final counts on these fixtures. Adaptive scheduling made 16 low-marginal-gain transitions and 78 context-triggered returns to action investigation; it did not demonstrate an accuracy advantage. The recorded counters separate proposal, point-value, role, fit, prediction, contrast and planning checks; they are not wall-time or equal-CPU claims, and role witness bookkeeping is not fully metered. Joint planning checked 822,368 candidate values versus 321,550 for adaptive and zero for random in the main calibrated group.

Uncalibrated controls withheld all 384 output and 768 effect forecasts, but still consumed their granted attempts. Misdeclared calibration produced 30 wrong output forecasts and 25 wrong effect forecasts across the three strategies. Denial cases withheld rather than inventing measurements. The ownership ambiguity demonstration shows one observational trace compatible with two ownership interpretations; this is an identifiability counterexample, not two independent hardware experiments.

In the transfer study, the witnessed-effect rule selected the action-first proposal for all eight source runs. It recovered 172/384 target output forecasts versus 228/384 for fresh joint inquiry and 172/384 for the opposite fixed order, all with no incorrect outputs. The reused and opposite arms also tied at 344 correct effects; fresh joint recovered 460 correct effects. Source measurement and model-fit costs are retained in the raw evidence and are additional to target costs. The source rule does not improve the studied targets; independent cognitive method invention or transferable developmental advantage is not demonstrated.

The exploratory initial adaptive implementation followed the action-first order exactly in the first small test. It was revised to permit context-triggered action revisits; the subsequent eight-seed evaluation was not a separately authored blind confirmation. Preflight raw records and summaries are archived separately, reflecting superseded code; only the final campaign is claimed as exactly replayable from this release. Negative results are intentionally preserved.

## Reproduction

From the repository root:

```sh
python -m unittest discover -s tests -p test_embodiment_v9.py -v
python -m ix_zero.embodiment_experiment --trials 8 --check --out .ixzero-stage2.json
python tools/verify_embodiment_v9.py .ixzero-stage2.json --replay
python tools/verify_embodiment_v9.py results/v9_stage2/campaign.json.gz --replay
python tools/verify_stage1_parent.py
python tools/reconstruct_v8.py --verify
python tools/verify_release.py
```

The independent verifier constructs its own catalog by enumerating binary matrices and testing row/column partitions, reconstructs host values from experiment specifications, checks every receipt and candidate refutation, and independently recomputes the output, effect and role scores. It separately checks fresh byte-identical replay. It audited 394 ledgers, 3,143 receipts, 6,272 output forecasts, 12,544 effect forecasts, 1,568 role judgments, and one Stage 1 bridge forecast. The prior 541 tests and 19 new tests passed locally in separate runs. This does not certify the hosted CI matrix; the original matrix is retained and new local checks are added.

## Remaining research

The stage delivers functional, bounded precursors. It does not establish autonomous ontology discovery, unrestricted self-modeling, causal agency under non-resetting hidden dynamics, independently learned curiosity, reliable curriculum transfer, source calibration inference, or AGI. Stage 3 and later stages remain separate authorized work. Do not merge these research results into a public AGI claim.

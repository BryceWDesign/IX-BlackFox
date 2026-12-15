# Wave 20 licensing and commercialization audit

**BlackFox v0.8.0 / IX-Zero v10.0.0 — licensing v2.0 revision.**

Purpose: remove the agreement-before-evaluation barrier without granting unrestricted operational or commercial redistribution rights. No software version change, no change to the cognitive or authority runtime, and no commercial, production, security or scientific certification claim.

## Review and corrective actions

| Surface | Corrective action |
| --- | --- |
| Root LICENSE | No-fee, unlimited-duration evaluation, including organizations, funded research, private modifications, authorized contractors and sandbox integration. A separate written agreement remains necessary for operational use, commercial services and distribution outside the limited grant. |
| COMMERCIAL.md | Clear eligibility examples, optional paid support, operational and OEM/service agreements, contact and evaluation entry point. No price or sales promises. |
| NOTICE.md and historical records | Preserve previous Apache-2.0 rights, original MIT terms and the exact earlier BlackFox license, commercial summary and notice under `docs/license-history/`. |
| Integrated IX-Zero and selected IX-Sally | New `LICENSE-COMPONENTS.md` supplies a BlackFox-specific grant for owner-controlled incorporated materials; effective upon owner-authorized publication. Original donor notices and source retained. |
| Source and binary packaging | Package metadata retains a non-OSI proprietary classification; includes root license, component grant, Apache text and notice. Integrated package contains a new explanatory notice without altering the original Zero runtime. Wheel auditor requires current notice bytes and matching metadata. |
| README and Windows instructions | Demonstrated independent post-dispatch verification and sandbox proof made easier to find; Wave 20 cognition retained as bounded research. Direct-to-main legacy instructions clearly marked historical. |
| Acceptance and release documents | Distinguish drafted grant from verified ownership, local results from hosted CI, and historical evidence from the new release. |

The preceding candidate's entire 1,415-entry manifest and external ZIP checksum were verified before editing. Source inventory, original donor notices and provenance files were reviewed, including the retained Zero donor reviews and original component addendum. No third-party copyright assignment, patent ownership, contributor agreement or complete Git history was independently verified. Original donor review records are not substitutes for legal chain-of-title checks. The retained archive does not contain all historical Zero evidence or upstream benchmark archives; earlier records referring to those materials remain historical. No license text or historical evidence was silently deleted.

## Use the commercial model in practice

1. Invite an engineer or lab to clone and run the local Wave 19 proof without a contract, fee or registration. Ask for intended use, integration friction and evidence needs; do not promise production readiness.
2. Offer a paid, separately scoped validation or integration engagement only when the evaluator wants assistance. A self-directed sandbox proof of concept remains free.
3. Agree on operational rights before actual use. For example, negotiate per organization, installation or program; define production scope, support, term, price, renewal, warranty/liability and security responsibilities in a separate agreement. Do not imply that the current repository grants these rights or that any specific price has market validation.
4. For managed services, OEM distribution or embedding, negotiate explicit redistribution and sublicensing rights. For acquisition or strategic partnership, negotiate ownership and rights separately.

The commercial opportunity depends on validated technical value, differentiation, support capacity, adoption and the customer's procurement process. This license creates a route to paid use; it cannot ensure profit or prevent independently developed competitors. Previously granted permissive licenses remain usable by recipients, including for commercial purposes under their own terms. The optional Zero engine has not shown a learning advantage against the strong conventional baseline. Do not sell that as a proven advantage.

## Owner review and external references

Before any public push, confirm rights in all included materials, approve the exact root license and component grant, and obtain qualified intellectual-property legal review of the custom terms and any future commercial agreement. There is no assertion that the author holds patents; the new license makes no express patent grant. No governing-law/forum selection was added without owner and counsel guidance. The first-breach cure period is 30 days, and permitted evaluation has no fixed time limit. Private evaluation collaboration is allowed, not unrestricted redistribution. The repository is source-available, not open source. The historical Apache and MIT permissions remain intact, including any independent rights that apply to code retained in the current tree. No public GitHub repository or Dot campaign was changed.

Reference points checked during this revision:

- Open Source Initiative, [Open Source Definition](https://opensource.org/osd): restrictions on fields of endeavor and redistribution are incompatible with open-source classification.
- Apache Software Foundation, [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0.html): previous copyright and patent grants retain their terms.
- GitHub, [Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service): public repository viewing and forking rights; contributor licensing and authorization obligations.

These references inform the drafting; they do not approve the custom license or establish enforceability.

## Actual checks on this revision

See the licensing-update section of `VALIDATION_REPORT.md` and logs under `validation/wave20/licensing-*`. Existing full regression counts are historical results from the preceding candidate; this licensing-only revision reruns focused release/documentation/inventory/impact tests and the live loopback proof. The remaining Ruff, Mypy, hosted Actions, Windows and live Docker checks were not executed in this revision and remain required before a green release claim.

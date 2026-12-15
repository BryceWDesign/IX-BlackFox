# Wave 20 publication review

The root license now permits free institutional and individual non-production evaluation under the IX-BlackFox Source-Available Commercial License v2.0. `LICENSE-COMPONENTS.md` supplies the release-specific grant for owner-controlled IX-Zero and IX-Sally materials, effective upon authorized publication by Bryce Lovell with the necessary rights. Original component notices and previously granted Apache-2.0 and MIT rights remain intact. This resolves the earlier drafting conflict, not independent verification of title. Before making the repository public, confirm rights in all included materials, review the new grant (qualified legal review recommended), and authorize publication of this exact distribution. No third-party rights are asserted. See [licensing audit](wave20-licensing-audit.md).

The original Zero archive contained approximately 919 MB of results. Those raw records are not replicated in this candidate; see `research/ix-zero-v10/ORIGINAL-MANIFEST.sha256` and `validation/wave20/source-provenance.json`. The retained research docs and tools reference some files only present in the original archive. Do not imply the complete historic campaign can be rerun from this ZIP alone.

## Owner authorization before any public push

- Confirm copyright and licensing authority for the new BlackFox, Zero and
  Sally grants, including contributions and copied/derived material. Check
  previous Apache releases and all dependency/third-party notices. If rights are
  uncertain, obtain permission or exclude the material before publication.
- Approve the exact LICENSE v2.0 and LICENSE-COMPONENTS.md terms; publication
  of this exact combined distribution with these terms by the authorized rights
  holder activates the component grant. No fabricated signature or prior
  approval is represented. A public review branch is also public distribution.
- Have qualified IP counsel review the custom terms, contribution policy,
  patents, disclaimers and intended commercial agreements. This revision is
  not legal advice or a guarantee of enforceability.
- Validate remaining CI gates; a private review checkout/repository may be
  used to check hosted workflows before public release. Do not represent
  passing local tests as hosted verification or production certification.

## Windows delivery preserving Git history

1. Verify the supplied Wave 20 ZIP against its separate SHA-256 file using `Get-FileHash -Algorithm SHA256 -LiteralPath <zip-path>`. Extract into a new local directory. From the extracted root, `python scripts/audit_wave20_release.py --zip <zip-path>` checks the complete archive without extracting members. Obtain the checksum through a trusted channel; an unsigned checksum is not publisher authentication.
2. Clone or use your existing clean checkout of `https://github.com/BryceWDesign/IX-BlackFox.git`; verify the current main branch against the supplied Wave 19 baseline. Do not overwrite uncommitted or newer upstream work.
3. Copy candidate files into the clean checkout using `robocopy <extracted-candidate-root> <checkout> /E /XD .git __pycache__ .pytest_cache .venv /XF *.pyc` (replace placeholders with actual quoted paths). Do not use `/MIR`, force-push, or delete the checkout's `.git` directory. Robocopy exit codes 0–7 are normal; 8+ indicate errors. Review all additions and changes.
4. From the checkout run:

```powershell
python -m pip install -e ".[dev]"
python -m ruff check .
python -m mypy src
python -m pytest -q
python examples/wave20/run.py --output "$env:TEMP\blackfox-wave20-proof"
python examples/wave20/verify.py "$env:TEMP\blackfox-wave20-proof\proof.json"
python examples/wave20/campaign.py --output "$env:TEMP\blackfox-wave20-proof\campaign.json"
python examples/wave20/design_campaign.py --output "$env:TEMP\blackfox-wave20-proof\design-campaign.json"
python examples/wave20/verify_design_campaign.py "$env:TEMP\blackfox-wave20-proof\design-campaign.json"
python examples/wave20/verify_development.py validation/wave20/session2-development-final.json.gz
python scripts/audit_wave20_release.py --root .
python -m pip wheel . --no-deps --wheel-dir "$env:TEMP\blackfox-wave20-wheel"
python scripts/audit_wave20_wheel.py --root . --wheel "$env:TEMP\blackfox-wave20-wheel\ix_blackfox-0.8.0-py3-none-any.whl"
git status --short
git diff --stat
```

5. Only after owner authorization, rights review and green local checks, commit on a review branch and push it for GitHub Actions validation:

```powershell
git switch -c wave20-release-candidate
git add -A
python scripts/audit_wave20_release.py --root . --tracked
# Stop if the exact manifest audit fails; investigate extra, missing or changed files.
git diff --cached --stat
git commit -m "Release Wave 20 with institutional evaluation and commercial licensing"
git push -u origin wave20-release-candidate
```

Review every GitHub Actions result before merging into main. Remote CI has not run for the candidate. No GitHub repository was modified by this preparation.

# GitHub delivery: IX-Zero v9.0.0

This is the final cumulative five-stage engineering package, not a new version after v9.0.0. The version remains 9.0.0. No push has been made. Before publication, keep Dot's original private research archive separate from the public repo. The existing license and component notices are unchanged.

Use a fresh Git clone to preserve repository history; do not initialize a replacement repo or force push. Extract the downloaded ZIP outside your clone. In PowerShell, set the two directory variables to your actual extracted folder and clean clone:

```powershell
git clone https://github.com/BryceWDesign/IX-Zero.git IX-Zero-v9-publish
$repo = (Resolve-Path .\IX-Zero-v9-publish).Path
$release = 'C:\path\to\extracted\IX-Zero-v9.0.0'
# Confirm the extracted folder contains pyproject.toml, MANIFEST.sha256 and .github.
robocopy $release $repo /E /XD .git __pycache__ .venv /XF *.pyc
if ($LASTEXITCODE -ge 8) { throw 'Copy failed' }
Set-Location $repo
python tools/verify_release.py
if ($LASTEXITCODE -ne 0) { throw 'Manifest verification failed' }
python tools/verify_stage4_parent.py
if ($LASTEXITCODE -ne 0) { throw 'Stage 4 recovery verification failed' }
python tools/reconstruct_v8.py --verify
if ($LASTEXITCODE -ne 0) { throw 'v8 recovery verification failed' }
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Unit tests failed' }
git status --short
git diff --stat
git branch --show-current
# Review all changed and newly added files before committing.
git add --all
git commit -m "Publish IX-Zero v9.0.0 cumulative developmental cognition research"
git push origin HEAD
```

Confirm that the branch is the intended publication branch before the push. A clean clone with the same baseline should contain no extra untracked private research data. The `robocopy` command deliberately avoids mirroring/deleting `.git` or other history. Inspect GitHub Actions after the push, including Ubuntu and Windows with Python 3.11 and 3.13. Local unit tests and archived evidence integrity do not certify the hosted matrix. Three inherited expensive replays exceeded the local time limit and remain required; see `results/v9_stage5/local-ci-status.json`. Do not mark a failing or unexecuted workflow green, and do not remove gates to force success.

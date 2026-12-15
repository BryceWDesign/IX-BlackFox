# GitHub delivery: IX-Zero v10.0.0

Final cumulative engineering handoff. Version remains 10.0.0. No GitHub push or Dot campaign restart has been performed. This is a bounded research release, not an AGI claim. Keep private Dot packets outside the public repository. Existing license and component notices remain in force.

Use a fresh clone to preserve history. From the parent of the extracted release directory:

```powershell
git clone https://github.com/BryceWDesign/IX-Zero.git IX-Zero-v10-publish
cd IX-Zero-v10-publish
git rev-parse HEAD
```

Check that the clone is at the intended published v9 baseline (the user reported `cbf93b5` for the v9 push). If it has advanced, inspect the intervening commits rather than overwriting unrelated changes. If the extracted release directory is the sibling `IX-Zero-v10.0.0`, then:

```powershell
robocopy "..\IX-Zero-v10.0.0" "." /E /XD .git __pycache__ .venv /XF *.pyc
python tools/verify_release.py
python tools/verify_milestone4_parent.py
python tools/reconstruct_v9.py --ancestors
git status --short
```

Robocopy exit codes 0–7 do not indicate copy failure; 8 or higher does. Stop on any failed verification or unexpected extra file. Do not use force push. After reviewing the changes:

```powershell
git config core.autocrlf false
git add -A
git commit -m "Release IX-Zero v10.0.0"
git push origin main
```

Check GitHub Actions. The complete inherited remote matrix has not been executed by this handoff. No remote green-build claim is made. All inherited verification gates remain present.

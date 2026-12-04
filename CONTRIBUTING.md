# Contributing to Project BIM Management System

Thank you for helping improve this MIT-licensed engineering software. The active construction-office application is in `office/`; the original BIM skeleton is in `src/`. Read the [release candidate scope and limitations](office/docs/release_candidate.md) before proposing changes.

## Local development

Use Python 3.11–3.13 (3.12 recommended). From the repository root:

```bash
python -m venv .venv
# Activate the virtual environment before installing dependencies.
python -m pip install -r office/requirements.txt
PYTHONPATH=office/src QT_QPA_PLATFORM=offscreen python -m pytest -q office/tests
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`, then use:

```powershell
$env:PYTHONPATH = "office/src"
$env:QT_QPA_PLATFORM = "offscreen"
python -m pytest -q office/tests
```

On Linux/macOS, activate with `source .venv/bin/activate`. Linux Qt may require system libraries listed in [CI](.github/workflows/office-ci.yml). Optional IFC checks require `office/requirements-ifc.txt`. Run the app from `office/` with PYTHONPATH set to `src` (see [README](README.md)).

## Contribution workflow

1. Check [existing issues](https://github.com/EtherealPhoenix69/IranSmartBIM/issues) before opening a new one.
2. Fork the repository, create a focused branch from `master`, and make a small, reviewable change.
3. Add regression tests for changed calculations or data handling; include expected results and units.
4. Run relevant tests and report the exact commands, environment, outcomes and skips.
5. Open a pull request against `master`, linking relevant issues and explaining limitations.

## Engineering and privacy requirements

- Use synthetic or explicitly shareable fixtures, never client drawings, personal data, production databases or secrets.
- For financial calculations, document the formula, units, rounding and contract assumptions. Do not imply statutory or engineering certification.
- For database changes, preserve existing data, test migrations and document backup/restore and rollback.
- For drawing import, distinguish raw drawing units from verified physical quantities; do not infer scale.
- Keep optional dependencies optional and report platform-specific behavior.
- Do not commit generated binaries or databases as part of routine changes.

## Good first contributions

Reproduce a reported bug with a minimal test, improve bilingual documentation, add synthetic drawing fixtures, or verify a calculation against a hand-worked example.

Follow the [code of conduct](CODE_OF_CONDUCT.md). Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

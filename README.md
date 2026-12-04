# Project BIM Management System

> Modular BIM and construction-office engineering platform focused on Iranian workflows.

Formerly named IranSmartBIM. See [renaming and database compatibility](office/docs/project_rename.md).

The original modular platform skeleton remains under `src/`. A separate, browsable desktop application is maintained under [`office/`](office/).

## Desktop application v1.0.0-rc.1

[Release candidate, verification gates and limitations](office/docs/release_candidate.md)

### Security and installer v0.9.9

[Security, backup/restore and Windows installer](office/docs/security_v099.md)

### Cost control v0.9.8

[Cost-control dashboard and calculation definitions](office/docs/cost_control_v098.md)

### Drawing import v0.9.7

[Resources](office/docs/resources_v096.md) | [Drawing quantity preview and limitations](office/docs/drawing_takeoff_v097.md)

### Contract finance v0.9.5

[Contract finance documentation](office/docs/finance_v095.md). The latest source is in `office/`. The v0.9.4 ZIP and historical validation notes below remain snapshots of that release.

### Previous release v0.9.4

The Python/PySide6 + SQLite desktop app supports multi-project contracts, the 1404 Abniyeh pricebook, takeoff/estimates, coefficients, statements, payment tracking and Excel/PDF reports.

- [Browse the full Office Professional source](office/)
- [Download source release ZIP](releases/v0.9.4/IranSmartBIM_Office_Professional_v0.9.4.zip)
- [v0.9.4 release notes](office/RELEASE_NOTES_v0.9.4.md)
- [Database migration and backup notes](office/docs/database_migrations.md)
- [Linux and Python CI workflow](.github/workflows/office-ci.yml)
- [Windows EXE build workflow](.github/workflows/office-windows.yml)

### Run source code

```bash
cd office
python -m pip install -r requirements.txt
# Set PYTHONPATH=src on Windows; use the following on macOS/Linux:
PYTHONPATH=src python -m project_bim_management_system.app
```

On Windows PowerShell, run `$env:PYTHONPATH = "src"` before `python -m project_bim_management_system.app`.

### Quality assurance

v0.9.4 local verification: 20 Python tests passed and the Qt GUI smoke test was skipped because PySide6 was unavailable locally. The five-storey regression estimate equalled cumulative statements (0 Rial discrepancy). GitHub Actions performs Python/Qt CI and a native Windows build when triggered; those results must be checked before declaring a Windows EXE validated.

## Office Professional v0.9.3

The previous package remains available under [`releases/v0.9.3/`](releases/v0.9.3/).

## License

MIT License.

# IranSmartBIM Office Professional 1.0.0-rc.1

This candidate integrates the office workflow releases 0.9.5–0.9.9. The original modular BIM skeleton is separate under root src/. This is an office cost and contract application, not an automatically certified structural design or complete BIM authoring system.

## Release gates
- Linux Python 3.11–3.13 tests; optional IfcOpenShell integration test.
- Native Windows tests, executable build, isolated packaged executable launch.
- Inno Setup build, silent install, installed EXE smoke test, uninstall and user-data preservation.
- Five-floor eight-line regression and direct database migration from actual 0.9.4 archive.
- Legacy financial records can be adopted only by explicit source reference and actual historical deduction amount; old quantity/price snapshots remain unchanged.

## Before a production stable release
- Interactive Windows acceptance with a real user and a copy of their production database.
- Review financial rules against the specific contract and relevant circulars. No built-in statutory-rate authority or automatic official-index adjustment is claimed.
- Real-world drawing acceptance: direct straight DXF/PDF vector geometry and explicit IFC quantities only. No scanned PDF OCR, complete geometry reconstruction or automatic engineering measurement/classification. Standard installer excludes optional IfcOpenShell.
- Installer is not code-signed. No authentication, multi-user access control or encrypted database claim.
- GitHub Actions artifacts expire; this candidate is not a permanent GitHub Releases binary until a versioned release is actually published.

Automated tests reduce risk but do not certify legal or engineering fitness. Do not silently overwrite production databases.

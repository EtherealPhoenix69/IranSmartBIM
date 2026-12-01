# IranSmartBIM Office Professional v0.9.4

The complete source is browsable under [`office/`](../../office/). The ZIP in this directory is a reproducible snapshot of the same version.

## Improvements
- Online SQLite backups with integrity validation (including WAL mode).
- Automatic one-time pre-migration snapshot for older databases.
- Status locking on approved statements and unknown takeoff ID validation.
- Earned-value progress separated from cash payments.
- UI takeoff grid remains read-only except through the saved edit dialog.
- 20 automated tests passed locally, Qt GUI smoke test skipped in local Linux due to missing PySide6.

See the [full release notes](../../office/RELEASE_NOTES_v0.9.4.md).

**Note:** Native Windows EXE creation and GUI startup are validated through GitHub Actions workflows; do not assume completion before CI results arrive.

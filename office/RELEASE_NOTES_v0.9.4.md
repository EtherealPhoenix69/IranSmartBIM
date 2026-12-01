# IranSmartBIM Office Professional v0.9.4

This version focuses on safe SQLite persistence, repeatable test automation and financial correctness.

- Verified SQLite online backups instead of file copying.
- One-time pre-migration snapshot for databases upgrading to schema version 94.
- Block regeneration of approved/locked statements and unknown project takeoff IDs.
- Dashboard financial progress reflects certified/registered work, while cash payments remain separate.
- Prevent editing table cells that appear editable but have no save binding.
- CI-compatible unit, smoke and five-storey regression checks.

The tests can run without a GUI. A Windows GUI build remains to be verified on a Windows runner.

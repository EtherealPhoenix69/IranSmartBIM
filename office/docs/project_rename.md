# Project BIM Management System

The full descriptive project name replaces the previous display name. No acronym or new commercial brand is used.

- Python package: `project_bim_management_system` (desktop application)
- Executable: `ProjectBIMManagementSystem.exe`
- Installer: `ProjectBIMManagementSystem-Setup-<version>.exe`
- Preferred GitHub repository name: `Project-BIM-Management-System`. The repository owner must rename it in GitHub Settings; the connected app has no administration access.

## Existing project data

The installer retains its existing AppId to preserve upgrade identity. Existing databases are never moved, deleted or silently copied by this naming change. New installations use `%LOCALAPPDATA%/Project BIM Management System/project_bim_management_system.db`. If that file does not exist and the legacy `%LOCALAPPDATA%/IranSmartBIM/iransmartbim.db` does, the application uses the legacy database in place. Source execution applies the same selection in the data directory. If both exist, the new path takes precedence; back up both and reconcile explicitly rather than merging automatically. The original skeleton uses a separate database with the same new filename and falls back to its previous `iran_smart_bim.db` when needed.

Historical source ZIPs, archived release notes and old commits retain the original identity for reproducibility, including the v0.9.4 migration fixture. The existing icon artwork is retained under a new filename. The version stays a release candidate, not a production-stable release. Existing local checkouts can update their remote after the repository owner changes the name.

"""Storage selection keeps existing databases accessible without copying or deleting them."""
from pathlib import Path

APP_NAME = "Project BIM Management System"
DATABASE_NAME = "project_bim_management_system.db"


def resolve_storage(base: Path, *, frozen: bool) -> tuple[Path, Path]:
    base = Path(base)
    root = base / APP_NAME if frozen else base
    target = root / DATABASE_NAME
    legacy_root = base / "IranSmartBIM" if frozen else base
    legacy = legacy_root / "iransmartbim.db"
    # A renamed database takes precedence; otherwise continue using legacy data in place.
    if not target.exists() and legacy.is_file():
        return legacy_root, legacy
    return root, target

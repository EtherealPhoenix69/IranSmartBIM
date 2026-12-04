from project_bim_management_system.identity import APP_NAME, DATABASE_NAME, resolve_storage


def test_fresh_install_uses_full_new_name(tmp_path):
    root, db = resolve_storage(tmp_path, frozen=True)
    assert root == tmp_path / APP_NAME
    assert db == root / DATABASE_NAME
    assert not root.exists()


def test_legacy_install_keeps_existing_database(tmp_path):
    old = tmp_path / 'IranSmartBIM'
    old.mkdir()
    db = old / 'iransmartbim.db'
    db.write_bytes(b'legacy')
    assert resolve_storage(tmp_path, frozen=True) == (old, db)
    assert db.read_bytes() == b'legacy'
    assert not (tmp_path / APP_NAME).exists()


def test_legacy_source_keeps_existing_database(tmp_path):
    db = tmp_path / 'iransmartbim.db'
    db.touch()
    assert resolve_storage(tmp_path, frozen=False) == (tmp_path, db)
    new = tmp_path / DATABASE_NAME
    new.touch()
    assert resolve_storage(tmp_path, frozen=False) == (tmp_path, new)

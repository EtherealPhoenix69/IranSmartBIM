"""Regression coverage for drawing imports and audit integrity."""
import pytest

from project_bim_management_system.db import connect
from project_bim_management_system.services.drawing_takeoff import (
    Measurement,
    apply_measurement,
    poly_measurements,
    preview,
)


@pytest.fixture
def import_db():
    con = connect(":memory:")
    try:
        con.execute("INSERT INTO projects(id,name) VALUES(1,'P1'),(2,'P2')")
        con.execute(
            "INSERT INTO takeoff_lines(id,project_id,item_code,description,unit,quantity,unit_price) "
            "VALUES(1,1,'X','length','m',7,100)"
        )
        con.commit()
        yield con
    finally:
        con.close()


@pytest.mark.parametrize(
    "pid,tid,digest,raw,factor,unit",
    [
        (2, 1, "a" * 64, 10, 1, "m"),
        (1, 999, "a" * 64, 10, 1, "m"),
        (1, 1, "a" * 64, 10, 1, "m2"),
        (1, 1, "invalid", 10, 1, "m"),
        (1, 1, "g" * 64, 10, 1, "m"),
        (1, 1, "a" * 64, 0, 1, "m"),
        (1, 1, "a" * 64, 10, -1, "m"),
        (1, 1, "a" * 64, 10, 10**12, "m"),
    ],
)
def test_rejected_import_leaves_database_unchanged(import_db, pid, tid, digest, raw, factor, unit):
    item = Measurement("DXF:1:0", "length", raw, "drawing unit")
    with pytest.raises(ValueError):
        apply_measurement(import_db, pid, tid, "fixture.dxf", digest, item, factor, unit)
    assert import_db.execute("SELECT quantity FROM takeoff_lines WHERE id=1").fetchone()[0] == 7
    assert import_db.execute("SELECT COUNT(*) FROM drawing_measurements").fetchone()[0] == 0
    assert not import_db.in_transaction


def test_import_adds_quantity_and_records_source_basename(import_db, tmp_path):
    item = Measurement("DXF:1:0", "length", 2500, "drawing unit")
    digest = "b" * 64
    result = apply_measurement(
        import_db, 1, 1, tmp_path / "synthetic.dxf", digest, item, "0.001", "m"
    )
    assert float(result) == pytest.approx(2.5)
    assert import_db.execute("SELECT quantity FROM takeoff_lines WHERE id=1").fetchone()[0] == pytest.approx(9.5)
    audit = import_db.execute("SELECT * FROM drawing_measurements").fetchone()
    assert audit["source_name"] == "synthetic.dxf"
    assert audit["source_sha256"] == digest
    assert audit["locator"] == item.locator
    assert float(audit["raw_quantity"]) == 2500
    assert float(audit["conversion"]) == pytest.approx(0.001)
    assert float(audit["converted_quantity"]) == pytest.approx(2.5)
    assert audit["target_unit"] == "m"


def test_open_and_closed_polyline_have_distinct_quantities():
    points = [(0, 0), (3, 0), (3, 4)]
    open_rows = poly_measurements(points, False, "fixture", "u", "u2")
    closed_rows = poly_measurements(points, True, "fixture", "u", "u2")
    assert {r.metric: r.value for r in open_rows} == {"length": 7}
    assert {r.metric: r.value for r in closed_rows} == {"length": 12, "area": 6}


@pytest.mark.parametrize("points", [[], [(0, 0)], [(0, 0), (float("nan"), 1)], [(1, 1), (1, 1)]])
def test_degenerate_geometry_is_not_a_measurement(points):
    assert poly_measurements(points, False, "fixture", "u", "u2") == []


def test_unsupported_format_is_rejected(tmp_path):
    path = tmp_path / "fixture.txt"
    path.write_text("not a drawing", encoding="utf-8")
    with pytest.raises(ValueError, match="Supported extensions"):
        preview(path)

"""Contract-specific finance snapshots; no statutory default rates."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN
import json

SCHEMA = """
CREATE TABLE IF NOT EXISTS deduction_rules(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 name TEXT NOT NULL, rate TEXT NOT NULL, basis TEXT NOT NULL, rounding TEXT NOT NULL,
 scope TEXT NOT NULL, effective_from TEXT NOT NULL, effective_until TEXT, source TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS statement_finance(
 statement_id INTEGER PRIMARY KEY REFERENCES statements(id) ON DELETE CASCADE,
 as_of TEXT NOT NULL, adjustment_source TEXT NOT NULL, work TEXT NOT NULL,
 adjustment TEXT NOT NULL, deductions TEXT NOT NULL, net TEXT NOT NULL, details_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS statement_audit(
 id INTEGER PRIMARY KEY AUTOINCREMENT, statement_id INTEGER NOT NULL REFERENCES statements(id) ON DELETE CASCADE,
 old_status TEXT NOT NULL, new_status TEXT NOT NULL, actor TEXT NOT NULL,
 changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
def number(v):
    d = Decimal(str(v))
    if not d.is_finite():
        raise ValueError("Non-finite monetary value")
    return d

def money(v):
    return number(v).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

def add_rule(con, project_id, name, rate, basis, rounding, scope, effective_from, effective_until, source):
    r = number(rate)
    start = date.fromisoformat(effective_from)
    end = date.fromisoformat(effective_until) if effective_until else None
    if not name.strip() or not source.strip() or not 0 <= r <= 100:
        raise ValueError("Name, contractual source and rate (0–100%) required")
    if basis not in ("work", "gross", "adjustment") or rounding not in ("half_up", "down"):
        raise ValueError("Unsupported deduction basis or rounding")
    if scope not in ("all", "interim", "final") or (end and end < start):
        raise ValueError("Invalid scope or effective date range")
    with con:
        con.execute("""INSERT INTO deduction_rules(project_id,name,rate,basis,rounding,scope,effective_from,effective_until,source)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (project_id,name.strip(),str(r),basis,rounding,scope,start.isoformat(),end.isoformat() if end else None,source.strip()))

def snapshot(con, sid, project_id, as_of, adjustment_source, scope="interim"):
    """Called inside statement transaction. Dates are Gregorian ISO, not display period."""
    day = date.fromisoformat(as_of).isoformat()
    if scope not in ("interim", "final"):
        raise ValueError("Invalid statement scope")
    work, adjustment = (money(v) for v in con.execute(
        "SELECT COALESCE(SUM(amount_current),0),COALESCE(SUM(adjustment_amount),0) FROM statement_lines WHERE statement_id=?",
        (sid,)).fetchone())
    gross = work + adjustment
    details = []
    total = Decimal(0)
    for row in con.execute("""SELECT * FROM deduction_rules WHERE project_id=? AND effective_from<=?
        AND (effective_until IS NULL OR effective_until>=?) AND scope IN ('all',?) ORDER BY id""",
        (project_id,day,day,scope)):
        bases = {"work":work,"gross":gross,"adjustment":adjustment}
        amount = (max(Decimal(0),bases[row["basis"]])*number(row["rate"])/100).quantize(
            Decimal("1"),rounding=ROUND_HALF_UP if row["rounding"]=="half_up" else ROUND_DOWN)
        details.append(dict(row) | {"amount":str(amount)})
        total += amount
    if total > max(Decimal(0),gross):
        raise ValueError("Deductions exceed nonnegative gross work")
    con.execute("""INSERT INTO statement_finance VALUES(?,?,?,?,?,?,?,?)
        ON CONFLICT(statement_id) DO UPDATE SET as_of=excluded.as_of,adjustment_source=excluded.adjustment_source,
        work=excluded.work,adjustment=excluded.adjustment,deductions=excluded.deductions,net=excluded.net,details_json=excluded.details_json""",
        (sid,day,adjustment_source,str(work),str(adjustment),str(total),str(gross-total),json.dumps(details,ensure_ascii=False)))

def adopt_legacy_statement(con, project_id, sid, as_of, actor, evidence, historical_deductions):
    """Attach verified historical financial data, without regenerating archived quantities.

    Historical deductions must come from the original certified documents; no
    current deduction rules or default rates are retroactively imposed.
    """
    day=date.fromisoformat(as_of).isoformat()
    if not actor.strip() or not evidence.strip(): raise ValueError("Actor and historical document reference required")
    deductions=money(historical_deductions)
    with con:
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT status FROM statements WHERE id=? AND project_id=?",(sid,project_id)).fetchone()
        if row is None: raise ValueError("Unknown statement")
        if con.execute("SELECT 1 FROM statement_finance WHERE statement_id=?",(sid,)).fetchone():
            raise ValueError("Financial snapshot already exists")
        sums=con.execute("""SELECT COALESCE(SUM(amount_current),0),COALESCE(SUM(adjustment_amount),0),
            COALESCE(SUM(final_amount),0),COUNT(*) FROM statement_lines WHERE statement_id=?""",(sid,)).fetchone()
        work,adjustment,gross=map(money,sums[:3])
        if sums[3]==0 or abs(work+adjustment-gross)>1:
            raise ValueError("Historical line totals do not reconcile; review source records before adoption")
        gross=work+adjustment
        if not 0<=deductions<=gross: raise ValueError("Historical deductions exceed gross or are negative")
        details=json.dumps([{"legacy_document":evidence.strip(),"actor":actor.strip(),"amount":str(deductions)}],ensure_ascii=False)
        con.execute("INSERT INTO statement_finance VALUES(?,?,?,?,?,?,?,?)",(sid,day,evidence.strip(),str(work),str(adjustment),str(deductions),str(gross-deductions),details))
        con.execute("INSERT INTO statement_audit(statement_id,old_status,new_status,actor) VALUES(?,?,?,?)",(sid,row["status"],row["status"],actor.strip()))

def expire_rule(con, project_id, rule_id, effective_until):
    """Expire a rule for future snapshots; already-issued snapshots never change."""
    day = date.fromisoformat(effective_until).isoformat()
    with con:
        rule = con.execute("SELECT effective_from FROM deduction_rules WHERE id=? AND project_id=?", (rule_id,project_id)).fetchone()
        if rule is None or day < rule["effective_from"]:
            raise ValueError("Invalid rule or expiry date")
        con.execute("UPDATE deduction_rules SET effective_until=? WHERE id=? AND project_id=?", (day,rule_id,project_id))


def transition(con, project_id, sid, target, actor):
    if not actor.strip():
        raise ValueError("Actor required")
    with con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT status,statement_no FROM statements WHERE id=? AND project_id=?", (sid,project_id)).fetchone()
        if row is None:
            raise ValueError("Statement not in active project")
        old = row["status"]
        if (old,target) not in {("draft","reviewed"),("reviewed","draft"),("reviewed","approved")}:
            raise ValueError("Invalid statement status transition")
        if target == "approved":
            if not con.execute("SELECT 1 FROM statement_finance WHERE statement_id=?", (sid,)).fetchone():
                raise ValueError("Legacy statement has no finance snapshot; regenerate the draft first")
            if con.execute("SELECT 1 FROM statements WHERE project_id=? AND statement_no<? AND status!='approved'",
                           (project_id,row["statement_no"])).fetchone():
                raise ValueError("Approve prior statements first")
        if target == "draft" and con.execute("SELECT 1 FROM statements WHERE project_id=? AND statement_no>?",
                                              (project_id,row["statement_no"])).fetchone():
            raise ValueError("Cannot reopen a statement with later periods")
        con.execute("UPDATE statements SET status=? WHERE id=?", (target,sid))
        con.execute("INSERT INTO statement_audit(statement_id,old_status,new_status,actor) VALUES(?,?,?,?)",(sid,old,target,actor.strip()))

def summary(con, project_id):
    approved = Decimal(0)
    gross = Decimal(0)
    adjustment = Decimal(0)
    deductions = Decimal(0)
    missing = 0
    for row in con.execute("""SELECT s.status,f.work,f.adjustment,f.deductions,f.net FROM statements s
        LEFT JOIN statement_finance f ON f.statement_id=s.id WHERE s.project_id=?""",(project_id,)):
        if row["status"] != "approved":
            continue
        if row["net"] is None:
            missing += 1
            continue
        gross += number(row["work"])
        adjustment += number(row["adjustment"])
        deductions += number(row["deductions"])
        approved += number(row["net"])
    paid = money(con.execute("SELECT COALESCE(SUM(amount),0) FROM project_payments WHERE project_id=?",(project_id,)).fetchone()[0])
    return {"work":gross,"adjustment":adjustment,"deductions":deductions,"approved":approved,
            "paid":paid,"outstanding":approved-paid,"legacy_approved_without_snapshot":missing}

"""Baseline-based earned value, separate from invoicing and cash receipts."""
from datetime import date
from decimal import Decimal
from .finance import number, money
from ..calculation import calculate_line
import json

SCHEMA = """
CREATE TABLE IF NOT EXISTS cost_baselines(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 baseline_date TEXT NOT NULL, label TEXT NOT NULL, budget TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS cost_baseline_lines(
 baseline_id INTEGER NOT NULL REFERENCES cost_baselines(id) ON DELETE CASCADE,
 source_takeoff_id INTEGER NOT NULL, item_code TEXT NOT NULL, unit TEXT NOT NULL,
 quantity TEXT NOT NULL, budget TEXT NOT NULL, PRIMARY KEY(baseline_id,source_takeoff_id)
);
CREATE TABLE IF NOT EXISTS cost_plan(
 baseline_id INTEGER NOT NULL REFERENCES cost_baselines(id) ON DELETE CASCADE,
 plan_date TEXT NOT NULL, cumulative_percent TEXT NOT NULL, PRIMARY KEY(baseline_id,plan_date)
);
CREATE TABLE IF NOT EXISTS actual_costs(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 cost_date TEXT NOT NULL, category TEXT NOT NULL, amount TEXT NOT NULL, reference TEXT NOT NULL,
 description TEXT NOT NULL, UNIQUE(project_id,reference)
);
"""
def capture_baseline(con,pid,label,day,coefficients):
    day=date.fromisoformat(day).isoformat()
    if not label.strip(): raise ValueError("Baseline label required")
    with con:
        con.execute("BEGIN IMMEDIATE")
        records=[]
        for row in con.execute("SELECT * FROM takeoff_lines WHERE project_id=? ORDER BY id",(pid,)):
            q=number(row["quantity"])
            if q<=0: continue
            b=calculate_line(row["quantity"],row["unit_price"],row["waste_pct"],row["transport_pct"],row["other_direct"],coefficients)
            value=money(b.final)
            if value<0: raise ValueError("Negative baseline line budget")
            records.append((row["id"],row["item_code"],row["unit"],str(q),str(value)))
        total=sum((number(x[-1]) for x in records),Decimal(0))
        if total<=0: raise ValueError("Baseline requires positive budget")
        bid=con.execute("INSERT INTO cost_baselines(project_id,baseline_date,label,budget) VALUES(?,?,?,?)",(pid,day,label.strip(),str(total))).lastrowid
        con.executemany("INSERT INTO cost_baseline_lines VALUES(?,?,?,?,?,?)",[(bid,*r) for r in records])
    return bid

def add_plan(con,pid,bid,day,pct):
    day=date.fromisoformat(day).isoformat(); value=number(pct)
    if not 0<=value<=100: raise ValueError("Plan percent must be in [0,100]")
    with con:
        con.execute("BEGIN IMMEDIATE")
        b=con.execute("SELECT baseline_date FROM cost_baselines WHERE id=? AND project_id=?",(bid,pid)).fetchone()
        if b is None or day<b["baseline_date"]: raise ValueError("Invalid baseline or plan date")
        for r in con.execute("SELECT * FROM cost_plan WHERE baseline_id=? AND plan_date!=?",(bid,day)):
            existing=number(r["cumulative_percent"])
            if (r["plan_date"]<day and existing>value) or (r["plan_date"]>day and existing<value): raise ValueError("Cumulative plan must be nondecreasing")
        con.execute("INSERT INTO cost_plan VALUES(?,?,?) ON CONFLICT(baseline_id,plan_date) DO UPDATE SET cumulative_percent=excluded.cumulative_percent",(bid,day,str(value)))

def add_cost(con,pid,day,category,amount,reference,description):
    day=date.fromisoformat(day).isoformat(); value=money(amount)
    if value<=0 or not reference.strip() or category not in ("material","labor","equipment","other"): raise ValueError("Positive actual cost, category and unique reference required")
    with con:
        con.execute("INSERT INTO actual_costs(project_id,cost_date,category,amount,reference,description) VALUES(?,?,?,?,?,?)",(pid,day,category,str(value),reference.strip(),description))

def metrics(con,pid,bid,as_of):
    day=date.fromisoformat(as_of).isoformat()
    b=con.execute("SELECT * FROM cost_baselines WHERE id=? AND project_id=?",(bid,pid)).fetchone()
    if b is None or day<b["baseline_date"]: raise ValueError("Invalid baseline or cutoff")
    bac=number(b["budget"])
    plan=con.execute("SELECT cumulative_percent FROM cost_plan WHERE baseline_id=? AND plan_date<=? ORDER BY plan_date DESC LIMIT 1",(bid,day)).fetchone()
    pv=money(bac*number(plan["cumulative_percent"])/100) if plan else None
    earned={}
    unmapped=0
    for row in con.execute("""SELECT sl.takeoff_line_id,sl.quantity_current FROM statement_lines sl
        JOIN statements s ON s.id=sl.statement_id JOIN statement_finance f ON f.statement_id=s.id
        WHERE s.project_id=? AND s.status='approved' AND f.as_of<=?""",(pid,day)):
        key=row["takeoff_line_id"]
        earned[key]=earned.get(key,Decimal(0))+number(row["quantity_current"])
    ev=Decimal(0); over=0
    for row in con.execute("SELECT * FROM cost_baseline_lines WHERE baseline_id=?",(bid,)):
        q=earned.pop(row["source_takeoff_id"],Decimal(0))
        base_q=number(row["quantity"])
        if q>base_q: over+=1
        ev+=number(row["budget"])*min(q,base_q)/base_q
    unmapped=sum(1 for q in earned.values() if q!=0)
    ev=money(ev)
    actual={x:Decimal(0) for x in ("material","labor","equipment","other")}
    count=0
    for r in con.execute("SELECT * FROM actual_costs WHERE project_id=? AND cost_date<=?",(pid,day)):
        actual[r["category"]]+=number(r["amount"]);count+=1
    ac=sum(actual.values())
    legacy=con.execute("""SELECT COUNT(*) FROM statements s LEFT JOIN statement_finance f ON f.statement_id=s.id
       WHERE s.project_id=? AND s.status='approved' AND f.statement_id IS NULL""",(pid,)).fetchone()[0]
    return {"BAC":bac,"PV":pv,"EV":ev,"AC":ac if count else None,
            "CV":ev-ac if count else None,"SV":ev-pv if pv is not None else None,
            "CPI":ev/ac if ac else None,"SPI":ev/pv if pv else None,
            "unmapped_quantity_groups":unmapped,"over_baseline_lines":over,"legacy_approved_without_snapshot":legacy,
            "actual_entries":count,"actual_by_category":actual}

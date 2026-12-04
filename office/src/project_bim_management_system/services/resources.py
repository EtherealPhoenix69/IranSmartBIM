"""Project-specific unit-price recipes and immutable applied analyses."""
from decimal import Decimal
import json
from .finance import number, money

SCHEMA = """
CREATE TABLE IF NOT EXISTS resources(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 code TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL, unit TEXT NOT NULL,
 unit_price TEXT NOT NULL, source TEXT NOT NULL, updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(project_id,code)
);
CREATE TABLE IF NOT EXISTS resource_recipe(
 takeoff_id INTEGER NOT NULL REFERENCES takeoff_lines(id) ON DELETE CASCADE,
 resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
 quantity TEXT NOT NULL, waste_percent TEXT NOT NULL,
 PRIMARY KEY(takeoff_id,resource_id)
);
CREATE TABLE IF NOT EXISTS applied_analyses(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 takeoff_id INTEGER REFERENCES takeoff_lines(id) ON DELETE SET NULL, item_code TEXT NOT NULL,
 unit TEXT NOT NULL, unit_price TEXT NOT NULL, details_json TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
CATEGORIES=("material","labor","equipment","other")

def save_resource(con,pid,code,name,category,unit,price,source):
    cost=number(price)
    if not all(str(x).strip() for x in (code,name,unit,source)) or cost<0 or category not in CATEGORIES:
        raise ValueError("Invalid resource: code, name, category, unit, source and nonnegative price required")
    with con:
        con.execute("""INSERT INTO resources(project_id,code,name,category,unit,unit_price,source)
            VALUES(?,?,?,?,?,?,?) ON CONFLICT(project_id,code) DO UPDATE SET
            name=excluded.name,category=excluded.category,unit_price=excluded.unit_price,
            source=excluded.source,updated_at=CURRENT_TIMESTAMP
            WHERE resources.unit=excluded.unit""",(pid,code.strip(),name.strip(),category,unit.strip(),str(cost),source.strip()))
        row=con.execute("SELECT id,unit FROM resources WHERE project_id=? AND code=?",(pid,code.strip())).fetchone()
        if row["unit"]!=unit.strip(): raise ValueError("A resource's unit cannot change; create a new code")
        return row["id"]

def set_recipe_line(con,pid,tid,rid,quantity,waste=0):
    q,w=number(quantity),number(waste)
    if q<0 or not 0<=w<=100: raise ValueError("Invalid quantity or resource waste")
    with con:
        if not con.execute("SELECT 1 FROM takeoff_lines WHERE id=? AND project_id=?",(tid,pid)).fetchone() or not con.execute("SELECT 1 FROM resources WHERE id=? AND project_id=?",(rid,pid)).fetchone():
            raise ValueError("Takeoff and resource must belong to active project")
        if q==0:
            con.execute("DELETE FROM resource_recipe WHERE takeoff_id=? AND resource_id=?",(tid,rid))
        else:
            con.execute("""INSERT INTO resource_recipe VALUES(?,?,?,?) ON CONFLICT(takeoff_id,resource_id)
                DO UPDATE SET quantity=excluded.quantity,waste_percent=excluded.waste_percent""",(tid,rid,str(q),str(w)))

def calculate_recipe(con,pid,tid):
    if not con.execute("SELECT 1 FROM takeoff_lines WHERE id=? AND project_id=?",(tid,pid)).fetchone(): raise ValueError("Unknown takeoff")
    components=[]
    breakdown={key:Decimal(0) for key in CATEGORIES}
    for row in con.execute("""SELECT r.*,l.quantity,l.waste_percent FROM resource_recipe l
        JOIN resources r ON r.id=l.resource_id WHERE l.takeoff_id=? AND r.project_id=? ORDER BY r.code""",(tid,pid)):
        cost=number(row["unit_price"])*number(row["quantity"])*(1+number(row["waste_percent"])/100)
        breakdown[row["category"]]+=cost
        components.append(dict(row)|{"cost":str(cost)})
    return {"components":components,"breakdown":breakdown,"unit_price":money(sum(breakdown.values()))}

def apply_recipe(con,pid,tid):
    """Update estimate price only; no retrospective repricing. Avoid duplicate waste."""
    with con:
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT * FROM takeoff_lines WHERE id=? AND project_id=?",(tid,pid)).fetchone()
        if row is None: raise ValueError("Unknown takeoff")
        result=calculate_recipe(con,pid,tid)
        if not result["components"] or result["unit_price"]<=0: raise ValueError("Recipe must have a positive calculated cost")
        if row["waste_pct"] and any(number(x["waste_percent"]) for x in result["components"]):
            raise ValueError("Remove takeoff-level waste or recipe waste before applying to avoid duplication")
        con.execute("INSERT INTO applied_analyses(project_id,takeoff_id,item_code,unit,unit_price,details_json) VALUES(?,?,?,?,?,?)",
                    (pid,tid,row["item_code"],row["unit"],str(result["unit_price"]),json.dumps(result["components"],ensure_ascii=False)))
        con.execute("UPDATE takeoff_lines SET unit_price=? WHERE id=? AND project_id=?",(float(result["unit_price"]),tid,pid))
    return result

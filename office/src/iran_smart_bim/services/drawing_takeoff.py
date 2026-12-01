"""Preview geometric and IFC quantity candidates. Never infer drawing scale."""
from dataclasses import dataclass
from pathlib import Path
from math import dist, isfinite
from hashlib import sha256
from .finance import number

SCHEMA = """
CREATE TABLE IF NOT EXISTS drawing_measurements(
 id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
 takeoff_id INTEGER REFERENCES takeoff_lines(id) ON DELETE SET NULL,
 source_name TEXT NOT NULL, source_sha256 TEXT NOT NULL, locator TEXT NOT NULL,
 metric TEXT NOT NULL, raw_quantity TEXT NOT NULL, raw_unit TEXT NOT NULL,
 conversion TEXT NOT NULL, converted_quantity TEXT NOT NULL, target_unit TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(takeoff_id,source_sha256,locator,metric)
);
"""
@dataclass(frozen=True)
class Measurement:
    locator: str
    metric: str
    value: float
    unit: str

def file_hash(path):
    digest=sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''): digest.update(chunk)
    return digest.hexdigest()

def poly_measurements(points,closed,locator,length_unit,area_unit):
    if len(points)<2 or any(not isfinite(float(v)) for pt in points for v in pt): return []
    if closed and points[0]!=points[-1]: points=[*points,points[0]]
    length=sum(dist(a,b) for a,b in zip(points,points[1:]))
    result=[Measurement(locator,"length",length,length_unit)] if length>0 else []
    if closed and len(points)>=4:
        # Shoelace area for a planar 2D simple polygon, not an engineering net area.
        area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:])))/2
        if area>0: result.append(Measurement(locator,"area",area,area_unit))
    return result

def dxf_candidates(path):
    import ezdxf
    doc=ezdxf.readfile(str(path))
    out=[]
    for entity in doc.modelspace():
        kind=entity.dxftype()
        loc=f"DXF:{entity.dxf.handle}:{entity.dxf.layer}"
        if kind=="LINE":
            a,b=tuple(entity.dxf.start),tuple(entity.dxf.end)
            length=dist(a,b)
            if isfinite(length) and length>0: out.append(Measurement(loc,"length",length,"drawing unit"))
        elif kind=="LWPOLYLINE":
            vertices=list(entity.get_points("xyb"))
            if any(abs(v[2])>1e-12 for v in vertices): continue
            out.extend(poly_measurements([(float(v[0]),float(v[1])) for v in vertices],entity.closed,loc,"drawing unit","drawing unit²"))
    return out

def _compose(old,new):
    a,b,c,d,e,f=old; g,h,i,j,k,l=new
    return (a*g+c*h,b*g+d*h,a*i+c*j,b*i+d*j,a*k+c*l+e,b*k+d*l+f)

def _point(matrix,x,y):
    a,b,c,d,e,f=matrix
    return (a*x+c*y+e,b*x+d*y+f)

def pdf_candidates(path):
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader=PdfReader(str(path))
    out=[]
    for page_no,page in enumerate(reader.pages,1):
        unit=float(page.get('/UserUnit',1))
        if not isfinite(unit) or unit<=0: raise ValueError("Invalid PDF UserUnit")
        matrix=(unit,0,0,unit,0,0); stack=[]; subpaths=[]; current=[]; closed=False; curved=False; sequence=0
        def flush():
            nonlocal current,closed,curved
            if current: subpaths.append((current,closed,curved))
            current=[]; closed=False; curved=False
        content=page.get_contents()
        if content is None: continue
        for operands,op in ContentStream(content,reader).operations:
            if op==b'q': stack.append(matrix)
            elif op==b'Q':
                if stack: matrix=stack.pop()
            elif op==b'cm': matrix=_compose(matrix,tuple(float(v) for v in operands))
            elif op==b'm':
                flush(); current=[_point(matrix,*map(float,operands))]
            elif op==b'l' and current: current.append(_point(matrix,*map(float,operands)))
            elif op==b'h': closed=True
            elif op==b're':
                flush(); x,y,w,h=map(float,operands)
                subpaths.append(([_point(matrix,*pt) for pt in [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]],True,False))
            elif op in (b'c',b'v',b'y'): curved=True
            elif op in (b'S',b's',b'f',b'F',b'f*',b'B',b'B*',b'b',b'b*',b'n'):
                if op in (b's',b'b',b'b*'): closed=True
                flush()
                if op!=b'n':
                    implicit=op in (b'f',b'F',b'f*',b'B',b'B*',b'b',b'b*')
                    for points,shut,unsupported in subpaths:
                        sequence+=1
                        if not unsupported:
                            out.extend(poly_measurements(points,shut or implicit,f"PDF:page{page_no}:path{sequence}","PDF pt","PDF pt²"))
                subpaths=[]
    return out

def ifc_candidates(path):
    try:
        import ifcopenshell
    except ImportError as exc:
        raise RuntimeError("IFC quantities require optional IfcOpenShell; install requirements-ifc.txt") from exc
    model=ifcopenshell.open(str(path))
    out=[]
    kinds={"IfcQuantityLength":("length","LengthValue"),"IfcQuantityArea":("area","AreaValue"),
           "IfcQuantityVolume":("volume","VolumeValue"),"IfcQuantityCount":("count","CountValue"),
           "IfcQuantityWeight":("weight","WeightValue")}
    for rel in model.by_type("IfcRelDefinesByProperties"):
        qset=rel.RelatingPropertyDefinition
        if not qset.is_a("IfcElementQuantity"): continue
        for element in rel.RelatedObjects:
            for quantity in qset.Quantities:
                kind=kinds.get(quantity.is_a())
                if not kind: continue
                metric,attr=kind; val=float(getattr(quantity,attr))
                if not isfinite(val) or val<=0: continue
                unit=getattr(quantity,"Unit",None)
                label=f"explicit IFC unit #{unit.id()}" if unit else "IFC model quantity unit (verify)"
                out.append(Measurement(f"IFC:{element.GlobalId}:{qset.Name}:{quantity.Name}:#{quantity.id()}",metric,val,label))
    return out

def preview(path):
    suffix=Path(path).suffix.lower()
    parser={".dxf":dxf_candidates,".pdf":pdf_candidates,".ifc":ifc_candidates}.get(suffix)
    if parser is None: raise ValueError("Supported extensions: DXF, PDF, IFC")
    before=file_hash(path)
    rows=parser(path)
    if file_hash(path)!=before: raise ValueError("File changed during preview")
    return before,rows

def apply_measurement(con,pid,tid,source_name,source_hash,item,conversion,target_unit):
    factor=number(conversion); raw=number(item.value)
    if raw<=0 or factor<=0 or len(source_hash)!=64 or any(c not in "0123456789abcdef" for c in source_hash):
        raise ValueError("Positive quantity, conversion and verified file hash required")
    quantity=raw*factor
    if quantity>number("1e12"): raise ValueError("Converted quantity exceeds supported range")
    with con:
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT quantity,unit FROM takeoff_lines WHERE id=? AND project_id=?",(tid,pid)).fetchone()
        if row is None or row["unit"].strip()!=target_unit.strip(): raise ValueError("Target unit does not match takeoff unit")
        con.execute("""INSERT INTO drawing_measurements(project_id,takeoff_id,source_name,source_sha256,locator,metric,raw_quantity,raw_unit,conversion,converted_quantity,target_unit)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (pid,tid,Path(source_name).name,source_hash,item.locator,item.metric,str(raw),item.unit,str(factor),str(quantity),target_unit))
        con.execute("UPDATE takeoff_lines SET quantity=? WHERE id=? AND project_id=?",(float(number(row["quantity"])+quantity),tid,pid))
    return quantity

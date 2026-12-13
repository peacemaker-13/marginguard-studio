"""Deterministic three-way reconciliation. No payment decisions."""
from collections import defaultdict
from contextlib import closing
from decimal import Decimal, InvalidOperation
from pathlib import Path
import csv, hashlib, json, sqlite3
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

HEADERS = {
    "orders": ("supplier","order_id","sku","currency","quantity","unit_price"),
    "deliveries": ("supplier","order_id","sku","currency","quantity","delivery_id"),
    "invoices": ("supplier","order_id","sku","currency","quantity","unit_price","invoice_id","line_id"),
}
CENTS = Decimal("0.01")

def number(v):
    try:
        d = Decimal(str(v))
        if not d.is_finite() or d < 0 or d > Decimal("1000000000000"):
            raise ValueError()
        return d
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"Invalid nonnegative numeric value: {v!r}") from None

def money(d):
    return str(d.quantize(CENTS))

def normalize(kind, rows):
    if kind not in HEADERS or not isinstance(rows, list):
        raise ValueError("Invalid document type or rows")
    result = []
    for n, raw in enumerate(rows, 2):
        if not isinstance(raw, dict):
            raise ValueError(f"{kind} row {n}: expected object")
        record = {}
        for field in HEADERS[kind]:
            v = raw.get(field)
            if v is None or isinstance(v, bool) or not str(v).strip():
                raise ValueError(f"{kind} row {n}: required {field}")
            if field in ("quantity", "unit_price"):
                try:
                    record[field] = number(v)
                except ValueError as exc:
                    raise ValueError(f"{kind} row {n}: {field}: {exc}") from None
            else:
                record[field] = str(v).strip()
        record["currency"] = record["currency"].upper()
        if len(record["currency"]) != 3 or not record["currency"].isascii() or not record["currency"].isalpha():
            raise ValueError(f"{kind} row {n}: currency must be three letters")
        if record["quantity"] == 0:
            raise ValueError(f"{kind} row {n}: quantity must be positive")
        result.append(record)
    return result

def validate_columns(keys, kind, source):
    named_keys = [key for key in keys if key]
    if len(set(named_keys)) != len(named_keys):
        raise ValueError(f"{source}: duplicate column names")
    missing = [field for field in HEADERS[kind] if field not in named_keys]
    if missing:
        raise ValueError(f"{source}: missing required columns: {', '.join(missing)}")


def read_rows(path, kind):
    path = Path(path)
    if path.stat().st_size > 30_000_000:
        raise ValueError("File exceeds 30 MB")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, strict=True)
            try:
                keys = next(reader, [])
                validate_columns(keys, kind, "CSV")
                out = []
                for row in reader:
                    if not row:
                        continue
                    if len(row) != len(keys):
                        raise ValueError(f"CSV line {reader.line_num}: expected {len(keys)} columns, got {len(row)}")
                    out.append(dict(zip(keys, row)))
                return out
            except csv.Error as exc:
                raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
    if suffix == ".xlsx":
        wb = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        try:
            rows=wb.worksheets[0].iter_rows(values_only=True)
            header = next(rows, ())
            keys = [str(x).strip() if x is not None else "" for x in header]
            validate_columns(keys, kind, "Worksheet")
            out = []
            for row in rows:
                if all(v is None for v in row): continue
                if any(isinstance(v,str) and v.startswith("=") for v in row):
                    raise ValueError("Formulas are not accepted in input")
                out.append(dict(zip(keys, row)))
            return out
        finally:
            wb.close()
    if suffix == ".pdf":
        from pypdf import PdfReader
        pdf = PdfReader(path)
        if pdf.is_encrypted: raise ValueError("Encrypted PDFs not supported")
        lines = []
        for page in pdf.pages:
            t = page.extract_text()
            if not t or not t.strip(): raise ValueError("Scanned PDF: manual transcription required")
            lines.extend(t.splitlines())
        # Strict machine-readable layout only; never guess arbitrary invoices.
        rows = [l for l in lines if l.startswith("MG|")]
        if not rows: raise ValueError("Unsupported PDF layout; use CSV/XLSX or MG| pipe-delimited PDF")
        result=[]
        for line in rows:
            cells=line.split("|")[1:]
            if len(cells)!=len(HEADERS[kind]): raise ValueError("Malformed PDF record")
            result.append(dict(zip(HEADERS[kind],cells)))
        return result
    raise ValueError("Supported formats: CSV, XLSX, text PDF with MG rows")

def key(row):
    return tuple(row[k] for k in ("supplier","order_id","sku","currency"))

def reconcile(payload):
    if not isinstance(payload, dict): raise ValueError("Expected JSON object")
    if set(payload) != set(HEADERS): raise ValueError("Expected orders, deliveries, invoices")
    data = {k: normalize(k,payload[k]) for k in HEADERS}
    orders = {}
    delivered = defaultdict(Decimal)
    ambiguous = set()
    issues = []
    totals = defaultdict(Decimal)
    def issue(code,r,detail,amount=None,*,values=None):
        currency=r["currency"]
        issues.append({"code":code,"supplier":r["supplier"],"order_id":r["order_id"],
                       "sku":r["sku"],"currency":currency,"invoice_id":r.get("invoice_id",""),
                       "line_id":r.get("line_id",""),"detail":detail,
                       "potential_exposure":money(amount) if amount is not None else None})
        if values is not None: issues[-1]["values"]=values
        if amount is not None: totals[currency]+=amount.quantize(CENTS)
    for r in data["orders"]:
        k=key(r)
        if k in orders: ambiguous.add(k); issue("AMBIGUOUS_ORDER",r,"Duplicate order/SKU: manual review")
        else: orders[k]=r
    seen_del=set()
    for r in data["deliveries"]:
        k=key(r); dk=(k,r["delivery_id"])
        if dk in seen_del:
            ambiguous.add(k); issue("DUPLICATE_DELIVERY",r,"Repeated delivery reference; review")
            continue
        seen_del.add(dk)
        if k not in orders: issue("UNMATCHED_DELIVERY",r,"Order/SKU/currency not found")
        delivered[k]+=r["quantity"]
    billed=defaultdict(Decimal)
    seen_lines=set()
    for r in data["invoices"]:
        k=key(r); ik=(r["supplier"],r["invoice_id"],r["line_id"])
        q,p=r["quantity"],r["unit_price"]
        if ik in seen_lines:
            issue("DUPLICATE_INVOICE_LINE",r,"Repeated supplier/invoice/line identifier; excluded from exposure total")
            continue
        seen_lines.add(ik)
        if k in ambiguous:
            issue("AMBIGUOUS_REFERENCE",r,"Order/delivery ambiguous; no monetary estimate")
            continue
        if k not in orders:
            issue("UNMATCHED_INVOICE",r,"No exact order/SKU/currency match; check references")
            continue
        o=orders[k]
        permitted=min(o["quantity"],delivered[k])
        covered=max(Decimal(0),min(q,permitted-billed[k]))
        uncovered=q-covered
        # Charge uncovered units at invoiced price, and overpricing only on covered units.
        if uncovered:
            issue("QUANTITY_EXCESS",r,
                  f"Billed {q}; remaining verified ordered/delivered quantity {covered}; excess {uncovered}",
                  uncovered*p, values={"billed":format(q,"f"),"verified":format(covered,"f"),"excess":format(uncovered,"f")})
        if p>o["unit_price"] and covered:
            issue("PRICE_INCREASE",r,f"Agreed {o['unit_price']}; billed {p}; covered quantity {covered}",
                  covered*(p-o["unit_price"]), values={"agreed":format(o["unit_price"],"f"),"billed":format(p,"f"),"covered":format(covered,"f")})
        billed[k]+=q
    serial=json.dumps(data,default=str,sort_keys=True,separators=(",",":"))
    return {"audit_id":hashlib.sha256(serial.encode()).hexdigest(),
            "counts":{k:len(v) for k,v in data.items()},
            "issues":issues,"potential_exposure_by_currency":{k:money(v) for k,v in sorted(totals.items())},
            "basis":"Net, excluding VAT. Estimated exposure, not confirmed recovery. No automatic payments."}

def persist(report, db):
    db=Path(db); db.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(db)) as c, c:
        c.execute("CREATE TABLE IF NOT EXISTS audits (id TEXT PRIMARY KEY, report TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        c.execute("INSERT OR IGNORE INTO audits(id,report) VALUES (?,?)",(report["audit_id"],json.dumps(report,ensure_ascii=False)))
    return report["audit_id"]

def safe_cell(v):
    if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@","\t","\r")):
        return "'" + v
    return v

def export_excel(report,path):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    wb=Workbook(); ws=wb.active; ws.title="Summary"
    ws.append(["MarginGuard AI","Review only — no automatic payment"])
    ws.append(["Audit ID",report["audit_id"]]); ws.append(["Basis", report["basis"]])
    ws.append(["Currency","Potential exposure (net)"])
    for cur,val in report["potential_exposure_by_currency"].items(): ws.append([cur,float(Decimal(val))])
    review=wb.create_sheet("Review")
    cols=("code","supplier","order_id","sku","currency","invoice_id","line_id","detail","potential_exposure")
    review.append(cols)
    for r in report["issues"]:
        review.append([float(Decimal(r[c])) if c=="potential_exposure" and r[c] is not None else safe_cell(r[c]) for c in cols])
    review.freeze_panes="A2"; review.auto_filter.ref=review.dimensions
    for sheet in wb:
        for cell in sheet[1]:
            cell.font=Font(bold=True,color="FFFFFF")
            cell.fill=PatternFill("solid",fgColor="12443E")
        for col in sheet.columns:
            width=min(72,max(14,max(len(str(c.value or "")) for c in col)+2))
            sheet.column_dimensions[get_column_letter(col[0].column)].width=width
    wb.save(path)

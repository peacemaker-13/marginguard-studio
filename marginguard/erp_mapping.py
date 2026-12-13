"""Strict, administrator-selected invoice CSV field mapping (no network)."""
import csv
import io
import re
from .audit import HEADERS, normalize

LIMIT = 2 * 1024 * 1024
FIELDS = set(HEADERS["invoices"])


def convert(raw, cfg):
    if not isinstance(cfg, dict) or set(cfg) != {"fields","delimiter","decimal","unit_column","unit","vendors","currencies"}:
        raise ValueError("Invalid mapping settings")
    fields, unit_col = cfg["fields"], cfg["unit_column"]
    if not isinstance(fields, dict) or set(fields) != FIELDS:
        raise ValueError("Map each canonical invoice field")
    names = [*fields.values(), unit_col]
    if not all(isinstance(s, str) and 0<len(s)<=80 and s.strip()==s for s in names) or len(set(names)) != len(names):
        raise ValueError("Field names must be distinct")
    delimiter, point = cfg["delimiter"], cfg["decimal"]
    if delimiter not in (",",";","\t") or point not in (".",","):
        raise ValueError("Unsupported delimiter or decimal")
    vendors, currencies = cfg["vendors"], cfg["currencies"]
    if not isinstance(vendors, dict) or not vendors or not all(isinstance(k,str) and k and isinstance(v,str) and v.strip() for k,v in vendors.items()):
        raise ValueError("Explicit vendor map required")
    if not isinstance(currencies, list) or not currencies or not all(isinstance(c,str) and re.fullmatch(r"[A-Z]{3}",c) for c in currencies):
        raise ValueError("Explicit currencies required")
    if cfg["unit"] != "EA":
        raise ValueError("Only individual units (EA) are implemented")
    if not 0 < len(raw) <= LIMIT or b"\0" in raw:
        raise ValueError("CSV size or encoding is invalid")
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),delimiter=delimiter,strict=True)
    pattern=re.compile(r"[0-9]{1,13}(?:"+re.escape(point)+r"[0-9]{1,6})?")
    rows=[]
    try:
        cols=next(reader,[])
        if set(cols)!=set(names) or len(cols)!=len(names):
            raise ValueError("CSV headers do not match mapping")
        for cells in reader:
            if len(cells)!=len(cols) or len(rows)>=5000:
                raise ValueError("Unsupported number of fields or records")
            data=dict(zip(cols,(c.strip() for c in cells)))
            r={key:data[col] for key,col in fields.items()}
            if data[unit_col]!="EA" or r["supplier"] not in vendors or r["currency"] not in currencies:
                raise ValueError("Unmapped supplier, unit or currency")
            r["supplier"]=vendors[r["supplier"]]
            for k in ("quantity","unit_price"):
                if not pattern.fullmatch(r[k]):
                    raise ValueError("Invalid decimal format")
                r[k]=r[k].replace(point,".")
            if any(not v or len(v)>120 for v in r.values()):
                raise ValueError("Missing or overlong invoice field")
            rows.append(r)
    except csv.Error:
        raise ValueError("Malformed accounting CSV") from None
    if not rows:
        raise ValueError("Accounting CSV has no rows")
    normalize("invoices", rows)
    return rows

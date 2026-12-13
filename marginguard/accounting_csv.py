"""Opt-in synthetic accounts-payable CSV adapter. No network or database writes."""
import argparse
import csv
import io
import re
import sys
from pathlib import Path

from .audit import HEADERS, normalize

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 5_000
FIELD_MAP = {
    "vendor_code": "supplier", "purchase_ref": "order_id", "item_code": "sku",
    "ccy": "currency", "billed_qty": "quantity", "net_unit_cost": "unit_price",
    "document_ref": "invoice_id", "document_line": "line_id",
}
VENDORS = {"V0001": "Demo Supplies"}
DECIMAL = re.compile(r"[0-9]{1,13}(?:,[0-9]{1,6})?")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,79}")


def convert(payload: bytes) -> list[dict[str, str]]:
    """Convert all lines or fail closed; duplicate invoice lines are preserved."""
    if len(payload) > MAX_BYTES:
        raise ValueError("CSV exceeds 2 MiB")
    try:
        source = payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("CSV must be UTF-8") from None
    reader = csv.reader(io.StringIO(source, newline=""), delimiter=";", strict=True)
    records = []
    try:
        header = next(reader, [])
        expected = {*FIELD_MAP, "uom"}
        if len(header) != len(expected) or set(header) != expected:
            raise ValueError("CSV line 1: columns do not match the synthetic AP schema")
        for cells in reader:
            location = f"CSV line {reader.line_num}"
            if len(records) >= MAX_ROWS:
                raise ValueError("CSV exceeds 5000 data rows")
            if len(cells) != len(header):
                raise ValueError(f"{location}: incorrect column count")
            raw = dict(zip(header, (cell.strip() for cell in cells)))
            if raw["vendor_code"] not in VENDORS:
                raise ValueError(f"{location}: unmapped vendor_code")
            if raw["ccy"] != "EUR" or raw["uom"] != "EA":
                raise ValueError(f"{location}: only EUR and EA are supported")
            for field in ("purchase_ref", "item_code", "document_ref", "document_line"):
                if not IDENTIFIER.fullmatch(raw[field]):
                    raise ValueError(f"{location}: invalid {field}")
            for field in ("billed_qty", "net_unit_cost"):
                if not DECIMAL.fullmatch(raw[field]):
                    raise ValueError(f"{location}: invalid {field}; use comma decimals without grouping")
                raw[field] = raw[field].replace(",", ".")
            row = {canonical: raw[field] for field, canonical in FIELD_MAP.items()}
            row["supplier"] = VENDORS[raw["vendor_code"]]
            try:
                normalize("invoices", [row])
            except ValueError:
                raise ValueError(f"{location}: quantity or unit price outside supported range") from None
            records.append(row)
    except csv.Error:
        raise ValueError(f"CSV line {reader.line_num}: malformed CSV") from None
    if not records:
        raise ValueError("CSV contains no invoice lines")
    return records


def main():
    parser = argparse.ArgumentParser(description="Convert the synthetic AP invoice CSV to MarginGuard CSV")
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        with args.source.open("rb") as source:
            rows = convert(source.read(MAX_BYTES + 1))
    except (OSError, ValueError) as exc:
        # Keep rejected batch content out of the error; don't emit a partial CSV.
        message = str(exc) if isinstance(exc, ValueError) else "could not read input file"
        parser.exit(2, f"Import rejected: {message}\n")
    writer = csv.DictWriter(sys.stdout, HEADERS["invoices"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()

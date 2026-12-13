from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from openpyxl import load_workbook
from marginguard.accounting_csv import MAX_BYTES, MAX_ROWS, convert

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/accounting/synthetic-ap.csv"


class AccountingCsvTests(unittest.TestCase):
    def test_exact_decimal_and_identifiers(self):
        raw = DEMO.read_bytes().replace(b"12,00", b"12,123456").replace(b"INV-100;1", b"INV-100;0001")
        rows = convert(b"\xef\xbb\xbf" + raw)
        self.assertEqual(rows[0]["unit_price"], "12.123456")
        self.assertEqual(rows[0]["line_id"], "0001")
        self.assertEqual(rows[1], rows[2])

    def test_schema_value_and_limit_rejections(self):
        base = DEMO.read_bytes()
        first, row, *_ = base.splitlines()
        for bad in (
            b"\xff", b"", first+b"\n", b"a"*(MAX_BYTES+1),
            first+b"\n"+(row+b"\n")*(MAX_ROWS+1),
            base.replace(b"vendor_code", b"item_code"),
            base.replace(b";EUR;", b";USD;"),
            base.replace(b";EA\n", b";KG\n"),
            base.replace(b"V0001", b"unmapped"),
            base.replace(b";100;", b";0;"),
            base.replace(b"12,00", b"1.012,00"),
            base.replace(b"12,00", b"1e5"),
            base.replace(b"INV-100", b"=2+2"),
            base.replace(b"INV-100", b'"unclosed', 1),
        ):
            with self.subTest(case=bad[:100]):
                with self.assertRaises(ValueError):
                    convert(bad)

    def test_rejection_outputs_no_partial_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp)/"bad.csv"
            payload = DEMO.read_bytes().splitlines()
            payload[-1] = payload[-1].replace(b"V0001", b"PRIVATE123")
            sample.write_bytes(b"\n".join(payload))
            result = subprocess.run([sys.executable, "-m", "marginguard.accounting_csv", str(sample)],
                                    cwd=ROOT, capture_output=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"CSV line 4", result.stderr)
            self.assertNotIn(b"PRIVATE123", result.stderr)

    def test_cli_to_workbook_and_idempotent_db(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            invoices, db, output = (Path(tmp)/name for name in ("invoices.csv", "test.sqlite", "test.xlsx"))
            with invoices.open("wb") as file:
                subprocess.run([sys.executable, "-m", "marginguard.accounting_csv", str(DEMO)],
                               cwd=ROOT, stdout=file, check=True)
            command = [sys.executable, "-m", "marginguard",
                       "--orders", "examples/orders.csv", "--deliveries", "examples/deliveries.csv",
                       "--invoices", str(invoices), "--db", str(db), "--output", str(output)]
            for _ in range(2):
                result = subprocess.run(command, cwd=ROOT, capture_output=True, check=True)
            report = json.loads(result.stdout)
            self.assertEqual(report["potential_exposure_by_currency"], {"EUR": "250.00"})
            self.assertEqual([item["code"] for item in report["issues"]],
                             ["QUANTITY_EXCESS", "PRICE_INCREASE", "DUPLICATE_INVOICE_LINE"])
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM audits").fetchone()[0], 1)
            wb = load_workbook(output, read_only=True)
            try:
                self.assertEqual(wb.sheetnames, ["Summary", "Review"])
                self.assertEqual(len(list(wb["Review"].values)), 4)
            finally:
                wb.close()

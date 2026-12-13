import base64
from io import BytesIO
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from fastapi.testclient import TestClient
from openpyxl import load_workbook, Workbook
from marginguard import api, upload
from marginguard.audit import HEADERS

ROOT = Path(__file__).resolve().parents[1]


def encoded(name, raw):
    return {"name": name, "data": base64.b64encode(raw).decode()}


def fixtures():
    return {k: encoded(f"{k}.csv", (ROOT / "examples" / f"{k}.csv").read_bytes()) for k in HEADERS}


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(api, "ROOT", Path(self.temp)))
        self.client = self.enterContext(TestClient(api.app, base_url="http://localhost"))

    def test_csv_report_and_repeat(self):
        data = fixtures()
        r = self.client.post("/audit/files", json=data, headers={"Origin": "http://localhost"})
        self.assertEqual(r.status_code, 200, r.text)
        report = r.json()
        self.assertEqual(report["potential_exposure_by_currency"], {"EUR": "250.00"})
        self.assertEqual(self.client.post("/audit/files", json=data).json(), report)
        with sqlite3.connect(Path(self.temp) / "audits.sqlite") as db:
            self.assertEqual(db.execute("select count(*) from audits").fetchone(), (1,))
        result = self.client.get("/reports/" + report["audit_id"])
        self.assertEqual(result.status_code, 200)
        with BytesIO(result.content) as io:
            wb = load_workbook(io)
            self.assertEqual(wb.sheetnames, ["Summary", "Review"])
            self.assertEqual(wb["Review"].max_row, 4)
            wb.close()

    def test_xlsx_and_samples(self):
        d = fixtures()
        sheet = Workbook()
        sheet.active.append(HEADERS["orders"])
        sheet.active.append(["Demo Supplies", "PO-100", "Tile-A", "EUR", 100, 10])
        sheet.active.append(["Demo Supplies", "PO-200", "Cement-B", "EUR", 30, 8])
        with BytesIO() as data:
            sheet.save(data)
            d["orders"] = encoded("example.xlsx", data.getvalue())
        sheet.close()
        self.assertEqual(self.client.post("/audit/files", json=d).status_code, 200)
        self.assertIn("Запустить демо", self.client.get("/").text)
        self.assertEqual(self.client.get("/samples/orders.csv").status_code, 200)
        self.assertEqual(self.client.get("/samples/demo.json").status_code, 404)

    def test_rejects_bad_file_and_no_audit(self):
        d = fixtures()
        for bad in (encoded("invoice.pdf", b"pdf"), encoded("bad.xlsx", b"bad zip"),
                    encoded("empty.csv", b""), encoded("invalid.csv", b"x,y\na,b\n"),
                    {"name":"corrupt.csv", "data":"%%%%"}):
            d["invoices"] = bad
            r = self.client.post("/audit/files", json=d)
            self.assertEqual(r.status_code, 422, r.text)
            self.assertIn("Счёт", r.json()["detail"])
        self.assertFalse((Path(self.temp) / "audits.sqlite").exists())

    def test_rejects_xlsx_expansion_and_xml_entities(self):
        d = fixtures()
        for data, max_uncompressed in (
            (b"<?xml version='1.0'?><!DOCTYPE a><a/>", 500),
            (b"<a>" + b" " * 1200 + b"</a>", 500),
            (b"<x><row r='1048576' /></x>", 500),
        ):
            with BytesIO() as raw:
                with ZipFile(raw, "w") as archive:
                    archive.writestr("xl/worksheets/sheet1.xml", data)
                d["orders"] = encoded("test.xlsx", raw.getvalue())
            with patch.object(upload, "MAX_EXPANDED", max_uncompressed):
                self.assertEqual(self.client.post("/audit/files", json=d).status_code, 422)

    def test_body_limit_and_local_request_boundary(self):
        with patch.object(api, "MAX_BODY", 40):
            self.assertEqual(self.client.post("/audit/files", json=fixtures()).status_code, 413)
        self.assertEqual(self.client.post("/audit/files", content="f").status_code, 415)
        self.assertEqual(self.client.post("/audit/files", json={}, headers={"Origin":"http://example.test"}).status_code, 403)
        self.assertEqual(self.client.get("/health", headers={"Host":"example.test"}).status_code, 400)

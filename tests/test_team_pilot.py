import base64
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from marginguard.erp_mapping import convert
from marginguard.team_api import create_app
from marginguard.team_store import Store

EX=Path(__file__).resolve().parents[1]/"examples"


def files(mapped=True):
    return {name:{"name":name+".csv","data":base64.b64encode(
        (EX/("accounting/synthetic-ap.csv" if name=="invoices" and mapped else name+".csv")).read_bytes()).decode()}
        for name in ("orders","deliveries","invoices")}


class TeamPilotTests(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name).resolve()
        self.store=Store(self.root)
        self.a=self.store.issue("alpha","operator")
        self.b=self.store.issue("bravo","operator")
        self.connector=self.store.issue("alpha","importer")
        self.config=json.loads((EX/"accounting/mapping.json").read_text())
        self.client=TestClient(create_app(self.root,self.config),base_url="http://127.0.0.1",
                               client=("127.0.0.1",51000))

    def h(self,token=None):
        return {"Authorization":"Bearer "+(token or self.a)}

    def seeded(self):
        r=self.client.post("/api/import",headers=self.h(self.connector),json={"mode":"mapped","files":files()})
        self.assertEqual(r.status_code,200,r.text)
        self.assertNotIn("report",r.json())
        return r.json()["audit_id"]

    def test_strict_admin_mapping(self):
        raw=(EX/"accounting/synthetic-ap.csv").read_bytes()
        rows=convert(raw,self.config)
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[0]["supplier"],"Demo Supplies")
        other={**self.config,"vendors":{"V0001":"Other supplier"}}
        self.assertEqual(convert(raw,other)[0]["supplier"],"Other supplier")
        with self.assertRaises(ValueError):
            convert(raw,{**self.config,"vendors":{"X":"Other supplier"}})

    def test_account_isolation_and_import_role(self):
        key=self.seeded()
        self.assertEqual(self.client.get("/api/audits").status_code,401)
        self.assertEqual(self.client.get("/api/audits",headers=self.h(self.b)).json(),[])
        self.assertEqual(self.client.get("/api/audits",headers=self.h(self.connector)).status_code,403)
        self.assertEqual(self.client.get(f"/api/audits/{key}/xlsx",headers=self.h(self.b)).status_code,404)
        self.assertEqual(self.client.get(f"/api/audits/{key}",headers=self.h(self.b)).status_code,404)
        self.assertEqual(self.client.patch(f"/api/audits/{key}/review",headers=self.h(self.b),json={"state":"reviewed"}).status_code,404)
        self.assertEqual(self.client.delete(f"/api/audits/{key}",headers=self.h(self.b)|{"X-Confirm-Audit":key}).status_code,404)

    def test_report_review_repeat_and_delete(self):
        key=self.seeded()
        a=self.client.post("/api/import",headers=self.h(),json={"mode":"mapped","files":files()})
        self.assertFalse(a.json()["created"])
        self.assertEqual(len(self.client.get("/api/audits",headers=self.h()).json()),1)
        x=self.client.get(f"/api/audits/{key}/xlsx",headers=self.h())
        wb=load_workbook(BytesIO(x.content),read_only=True,data_only=True)
        try:
            self.assertEqual(wb["Summary"]["B5"].value,250)
            self.assertEqual(len(list(wb["Review"].values)),4)
        finally:
            wb.close()
        accepted=self.client.patch(f"/api/audits/{key}/review",headers=self.h(),json={"state":"follow_up"})
        self.assertEqual(accepted.json(),{"state":"follow_up","payment_authorized":False})
        self.assertEqual(self.client.get(f"/api/audits/{key}",headers=self.h()).json()["state"],"follow_up")
        self.assertEqual(self.client.delete(f"/api/audits/{key}",headers=self.h()).status_code,422)
        self.client.post("/api/import",headers=self.h(self.b),json={"mode":"mapped","files":files()})
        self.assertEqual(self.client.delete(f"/api/audits/{key}",headers=self.h()|{"X-Confirm-Audit":key}).status_code,204)
        self.assertEqual(self.client.get(f"/api/audits/{key}",headers=self.h()).status_code,404)
        self.assertEqual(self.client.get(f"/api/audits/{key}",headers=self.h(self.b)).status_code,200)

    def test_revocation_and_rotation(self):
        new=self.store.issue("alpha","operator")
        self.assertEqual(self.client.get("/api/audits",headers=self.h()).status_code,401)
        self.assertEqual(self.client.get("/api/audits",headers=self.h(new)).status_code,200)
        self.store.revoke("alpha","operator")
        self.assertEqual(self.client.get("/api/audits",headers=self.h(new)).status_code,401)

    def test_bad_import_never_writes(self):
        f=files()
        f["invoices"]["data"]=base64.b64encode(b"unmapped,fields\na,b\n").decode()
        bad=self.client.post("/api/import",headers=self.h(self.connector),json={"mode":"mapped","files":f})
        self.assertEqual(bad.status_code,422)
        self.assertEqual(self.client.get("/api/audits",headers=self.h()).json(),[])

    def test_only_local_http_and_safe_browser_defaults(self):
        page=self.client.get("/")
        self.assertIn("frame-ancestors 'none'",page.headers["content-security-policy"])
        self.assertEqual(page.headers["cache-control"],"no-store")
        self.assertEqual(self.client.get("/demo/orders.csv").status_code,404)
        self.assertEqual(self.client.get("/api/audits",headers=self.h()|{"Origin":"https://other.invalid"}).status_code,403)
        remote=TestClient(create_app(self.root),base_url="http://127.0.0.1",client=("192.0.2.1",51000))
        self.assertEqual(remote.get("/").status_code,403)

    def test_ocr_never_imports_and_has_no_authorization_shortcut(self):
        with patch("marginguard.ocr_draft.read_image",return_value={"lines":[{"text":"250.00"}],"draft_only":True,"manual_review_required":True}):
            scan={"Content-Type":"image/png"}
            self.assertEqual(self.client.post("/api/ocr",content=b"fixture",headers=scan).status_code,401)
            self.assertEqual(self.client.post("/api/ocr",content=b"fixture",headers=scan|self.h(self.connector)).status_code,403)
            r=self.client.post("/api/ocr",content=b"fixture",headers=scan|self.h())
            self.assertEqual(r.status_code,200)
            self.assertTrue(r.json()["manual_review_required"])
            self.assertFalse(r.json()["imported"])
            self.assertEqual(self.client.get("/api/audits",headers=self.h()).json(),[])

    def test_retention_uses_workspace_and_dry_run(self):
        key=self.seeded()
        self.client.post("/api/import",headers=self.h(self.b),json={"mode":"mapped","files":files()})
        with self.store.open() as db:
            db.execute("UPDATE audits SET created='2000-01-01 00:00:00'")
        self.assertEqual(self.store.aged("alpha",30),1)
        self.assertIsNotNone(self.store.get("alpha",key))
        self.assertEqual(self.store.aged("alpha",30,apply=True),1)
        self.assertIsNone(self.store.get("alpha",key))
        self.assertIsNotNone(self.store.get("bravo",key))

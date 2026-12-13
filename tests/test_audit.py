import copy,json,tempfile,unittest,sqlite3
from contextlib import closing
from pathlib import Path
from openpyxl import load_workbook,Workbook
from marginguard.audit import reconcile,read_rows,persist,export_excel,HEADERS
ROOT=Path(__file__).resolve().parents[1]
def sample():
    return {k:read_rows(ROOT/"examples"/(k+".csv"),k) for k in HEADERS}
class AuditTests(unittest.TestCase):
    def test_demo(self):
        r=reconcile(sample())
        self.assertEqual(r["potential_exposure_by_currency"],{"EUR":"250.00"})
        self.assertEqual([i["code"] for i in r["issues"]],["QUANTITY_EXCESS","PRICE_INCREASE","DUPLICATE_INVOICE_LINE"])
    def test_clean(self):
        a=sample();a["invoices"]=[a["invoices"][1]]
        self.assertEqual(reconcile(a)["issues"],[])
    def test_split_invoices(self):
        a=sample(); i=a["invoices"][0]; i["quantity"]="50"; j=copy.deepcopy(i); j["invoice_id"]="INV-X";a["invoices"]=[i,j]
        self.assertEqual(reconcile(a)["potential_exposure_by_currency"],{"EUR":"250.00"})
    def test_partial_deliveries_are_allocated_once_and_capped_by_order(self):
        data = sample()
        delivery = data["deliveries"][0]
        data["deliveries"] = [
            dict(delivery, quantity="25"),
            dict(delivery, quantity="35", delivery_id="DN-101"),
        ]
        invoice = data["invoices"][0]
        data["invoices"] = [
            dict(invoice, quantity="40", unit_price="10"),
            dict(invoice, quantity="30", invoice_id="INV-101"),
        ]
        report = reconcile(data)
        self.assertEqual(
            [(issue["code"], issue["invoice_id"], issue["potential_exposure"])
             for issue in report["issues"]],
            [("QUANTITY_EXCESS", "INV-101", "120.00"), ("PRICE_INCREASE", "INV-101", "40.00")],
        )
        self.assertEqual(report["potential_exposure_by_currency"], {"EUR": "160.00"})

        data["orders"][0]["quantity"] = "50"
        report = reconcile(data)
        self.assertEqual(
            [issue["potential_exposure"] for issue in report["issues"]],
            ["240.00", "20.00"],
        )
        self.assertEqual(report["potential_exposure_by_currency"], {"EUR": "260.00"})

    def test_duplicate_invoice_line_is_scoped_to_supplier(self):
        data = sample()
        for kind in HEADERS:
            row = data[kind][0]
            data[kind] = [row, dict(row, supplier="Other Supplies")]
        data["invoices"].append(dict(data["invoices"][0]))
        report = reconcile(data)
        self.assertEqual(
            [(issue["supplier"], issue["code"], issue["potential_exposure"])
             for issue in report["issues"]],
            [
                ("Demo Supplies", "QUANTITY_EXCESS", "60.00"),
                ("Demo Supplies", "PRICE_INCREASE", "190.00"),
                ("Other Supplies", "QUANTITY_EXCESS", "60.00"),
                ("Other Supplies", "PRICE_INCREASE", "190.00"),
                ("Demo Supplies", "DUPLICATE_INVOICE_LINE", None),
            ],
        )
        self.assertEqual(report["potential_exposure_by_currency"], {"EUR": "500.00"})

    def test_matched_currencies_have_independent_quantities_and_totals(self):
        data = sample()
        for kind in HEADERS:
            data[kind] = [data[kind][0]]
        for kind in HEADERS:
            usd = dict(data[kind][0], currency="USD")
            if kind == "invoices":
                usd.update(invoice_id="INV-USD", quantity="96", unit_price="10")
            data[kind].append(usd)
        data["invoices"].append(dict(data["invoices"][0], currency="GBP", invoice_id="INV-GBP"))
        report = reconcile(data)
        self.assertEqual(report["potential_exposure_by_currency"], {"EUR": "250.00", "USD": "10.00"})
        self.assertEqual(
            [(issue["currency"], issue["code"], issue["potential_exposure"])
             for issue in report["issues"]],
            [
                ("EUR", "QUANTITY_EXCESS", "60.00"),
                ("EUR", "PRICE_INCREASE", "190.00"),
                ("USD", "QUANTITY_EXCESS", "10.00"),
                ("GBP", "UNMATCHED_INVOICE", None),
            ],
        )
    def test_mixed_currency(self):
        a=sample(); a["invoices"][0]["currency"]="USD"
        r=reconcile(a)
        self.assertEqual(r["issues"][0]["code"],"UNMATCHED_INVOICE")
        self.assertNotIn("USD",r["potential_exposure_by_currency"])
    def test_unmatched(self):
        a=sample(); a["invoices"][0]["order_id"]="NOPE"
        self.assertEqual(reconcile(a)["issues"][0]["code"],"UNMATCHED_INVOICE")
    def test_invalid(self):
        for v in ["NaN","-1","x","Infinity","0"]:
            a=sample();a["invoices"][0]["quantity"]=v
            with self.subTest(v=v),self.assertRaises(ValueError):reconcile(a)
    def test_missing(self):
        a=sample();del a["orders"][0]["sku"]
        with self.assertRaises(ValueError):reconcile(a)
    def test_duplicate_delivery_needs_review(self):
        a=sample();a["deliveries"].append(a["deliveries"][0])
        r=reconcile(a);self.assertIn("AMBIGUOUS_REFERENCE",[i["code"] for i in r["issues"]])
        self.assertEqual(r["potential_exposure_by_currency"],{})
    def test_persistence_idempotence(self):
        r=reconcile(sample())
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"audit.db";persist(r,path);persist(r,path)
            with closing(sqlite3.connect(path)) as c:
                self.assertEqual(c.execute("SELECT count(*) FROM audits").fetchone()[0],1)
    def test_malformed_csv_records(self):
        header = ",".join(HEADERS["orders"])
        cases = [
            ("", "missing required columns"),
            ("supplier,order_id\n", "missing required columns"),
            (header + ",quantity\n", "duplicate column names"),
            (header + "\nDemo,PO-1,A,EUR,1\n", "CSV line 2: expected 6 columns, got 5"),
            (header + "\nDemo,PO-1,A,EUR,1,10,extra\n", "CSV line 2: expected 6 columns, got 7"),
            (header + '\n"Demo,PO-1,A,EUR,1,10\n', "CSV line 2"),
        ]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "orders.csv"
            for contents, error in cases:
                with self.subTest(contents=contents):
                    path.write_text(contents, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, error):
                        read_rows(path, "orders")
            path.write_text(header + "\nDemo,PO-1,A,EUR,bad,10\n", encoding="utf-8")
            data = sample()
            data["orders"] = read_rows(path, "orders")
            with self.assertRaisesRegex(ValueError, "orders row 2: quantity"):
                reconcile(data)

    def test_xlsx_review_traces_sqlite_audit_and_preserves_evidence(self):
        report = reconcile(sample())
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "audit.db"
            output = Path(d) / "report.xlsx"
            persist(report, db)
            export_excel(report, output)
            with closing(sqlite3.connect(db)) as connection, closing(load_workbook(output)) as workbook:
                summary = list(workbook["Summary"].values)
                audit_id = summary[1][1]
                self.assertEqual(summary[1], ("Audit ID", report["audit_id"]))
                stored, = connection.execute("SELECT report FROM audits WHERE id = ?", (audit_id,)).fetchone()
                stored_report = json.loads(stored)
                self.assertEqual(stored_report, report)
                self.assertEqual(summary[2], ("Basis", report["basis"]))
                self.assertEqual(summary[4:], [("EUR", 250)])
                columns, *rows = workbook["Review"].values
                self.assertEqual(columns, (
                    "code", "supplier", "order_id", "sku", "currency",
                    "invoice_id", "line_id", "detail", "potential_exposure",
                ))
                expected_rows = []
                for issue in stored_report["issues"]:
                    amount = issue["potential_exposure"]
                    expected_rows.append(tuple(issue[column] for column in columns[:-1])
                                         + (float(amount) if amount is not None else None,))
                self.assertEqual(rows, expected_rows)
                self.assertEqual([row[-1] for row in rows], [60, 190, None])
    def test_excel_roundtrip_and_injection(self):
        a=sample(); a["invoices"][0]["sku"]="=BAD()"
        r=reconcile(a)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.xlsx";export_excel(r,p);w=load_workbook(p)
            self.assertEqual(w.sheetnames,["Summary","Review"])
            self.assertTrue(all(c.data_type!="f" for s in w for row in s for c in row))
            self.assertTrue(w["Review"]["D2"].value.startswith("'="));w.close()
    def test_xlsx_input(self):
        a=sample()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"orders.xlsx";w=Workbook();w.active.append(HEADERS["orders"]);w.active.append([a["orders"][0][k] for k in HEADERS["orders"]]);w.save(p)
            self.assertEqual(read_rows(p,"orders"),[a["orders"][0]])
            w.active["F2"]="=1+1";w.save(p)
            with self.assertRaises(ValueError): read_rows(p,"orders")
    def test_xlsx_uses_first_sheet_and_rejects_duplicate_columns(self):
        row = sample()["orders"][0]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "orders.xlsx"
            with closing(Workbook()) as workbook:
                first = workbook.active
                first.append(HEADERS["orders"])
                first.append([row[field] for field in HEADERS["orders"]])
                workbook.active = workbook.create_sheet("Cover")
                workbook.save(path)
                self.assertEqual(read_rows(path, "orders"), [row])
                first["G1"] = " quantity "
                workbook.save(path)
                with self.assertRaisesRegex(ValueError, "duplicate column names"):
                    read_rows(path, "orders")
    def test_workflow_json(self):
        wf=json.loads((ROOT/"n8n/marginguard-workflow.json").read_text())
        self.assertIs(wf["active"], False)
        trigger, synthetic, audit = wf["nodes"]
        self.assertEqual(len({node["id"] for node in wf["nodes"]}), 3)
        self.assertEqual([node["type"] for node in wf["nodes"]], [
            "n8n-nodes-base.manualTrigger", "n8n-nodes-base.code", "n8n-nodes-base.httpRequest",
        ])
        self.assertEqual(wf["connections"], {
            trigger["name"]: {"main": [[{"node": synthetic["name"], "type": "main", "index": 0}]]},
            synthetic["name"]: {"main": [[{"node": audit["name"], "type": "main", "index": 0}]]},
        })
        self.assertEqual(audit["parameters"], {
            "method": "POST", "url": "http://127.0.0.1:8000/audit",
            "sendBody": True, "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify($json) }}", "options": {},
        })
        self.assertTrue(all("credentials" not in node for node in wf["nodes"]))
    def test_pdf_supported_and_reject(self):
        try: from reportlab.pdfgen import canvas
        except ImportError: self.skipTest("reportlab fixture generator unavailable")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.pdf";c=canvas.Canvas(str(p));c.drawString(30,700,"MG|Demo Supplies|PO-100|Tile-A|EUR|100|10");c.save()
            self.assertEqual(read_rows(p,"orders"),[sample()["orders"][0]])
            p=Path(d)/"b.pdf";c=canvas.Canvas(str(p));c.drawString(30,700,"Invoice not in supported layout");c.save()
            with self.assertRaises(ValueError):read_rows(p,"orders")
    def test_api(self):
        from fastapi.testclient import TestClient
        import marginguard.api as api
        with tempfile.TemporaryDirectory() as d:
            old=api.ROOT;api.ROOT=Path(d)
            try:
                c=TestClient(api.app,base_url="http://localhost");self.assertEqual(c.get("/health").status_code,200);self.assertIn("MarginGuard AI",c.get("/").text)
                r=c.post("/audit",json=sample());self.assertEqual(r.status_code,200)
                self.assertEqual(r.json()["potential_exposure_by_currency"],{"EUR":"250.00"})
                self.assertEqual(c.get("/reports/"+r.json()["audit_id"]).status_code,200)
                self.assertEqual(c.post("/audit",json={}).status_code,422)
            finally:api.ROOT=old

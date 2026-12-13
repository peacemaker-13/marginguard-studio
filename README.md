# MarginGuard Studio

A local purchasing reconciliation tool that matches purchase orders, delivery notes and invoices before payment. Built as a portfolio project at the intersection of logistics operations and Python automation.

[View the full interface preview](docs/studio-preview.png)

![MarginGuard Studio with synthetic data](docs/studio-preview.png)

## What it demonstrates

- **Reconciliation:** flag excess quantities, prices above agreement and duplicate invoice lines without counting a duplicate twice.
- **Traceable review:** inspect the source references, change review status and export an Excel workbook with a review sheet.
- **Practical automation:** map accounting CSV fields and import through n8n using a restricted import credential. Replaying a batch does not create another audit.
- **Local controls:** separate workspaces, distinguish operator and integration access, and delete or retain reports by workspace.
- **Reusable interface:** English, Russian and Greek with a guide, a mobile layout and offline OCR drafts. Scanned numbers require human review.

The sample finds **three findings and €250 in potential discrepancies before VAT**. These are fictional amounts, not claimed savings. The tool does not approve or make payments.

## Run the demo

Python 3.12+ on macOS or Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
bash scripts/run-demo.sh
```

Open `http://127.0.0.1:8771/`, paste the temporary key printed in your terminal, choose a language, and select **Try sample data**. The app binds only to localhost. Demo records are temporary and are removed after normal shutdown. Use the bundled examples, not customer invoices.

For OCR, install the Python packages in `requirements-ocr.txt` and local Poppler and Tesseract. Add the English or Greek Tesseract language data before processing the corresponding documents. Structured CSV/XLSX and the demo work without OCR. See [the workflow notes](docs/workflow.md).

## Tests and design

```bash
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-ocr.txt
.venv/bin/python -m unittest discover -v
```

Python / FastAPI / SQLite / openpyxl, with a small browser UI and a local n8n example. Financial calculations use decimal arithmetic. The browser flow was exercised with Playwright, and two authenticated n8n imports were checked against one stored audit. The public test suite uses synthetic data only.

**Scope:** a local pilot and portfolio sample. It has not been connected to a live customer accounting system or validated for a public multi-tenant deployment. OCR output is a draft, not financial input.

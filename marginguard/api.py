"""Private prototype API. Run only on a loopback address."""
import json
import os
from pathlib import Path
import tempfile

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .audit import HEADERS, export_excel, persist, reconcile
from .ui import HTML
from .upload import MAX_BODY, inspect_upload

app = FastAPI(title="MarginGuard AI", version="0.2.0")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
ROOT = Path(os.environ.get("MARGINGUARD_RUNTIME", "runtime"))
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def save(report):
    persist(report, ROOT / "audits.sqlite")
    reports = ROOT / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    target = reports / (report["audit_id"] + ".xlsx")
    if not target.is_file():
        with tempfile.TemporaryDirectory(dir=reports, prefix=".export-") as directory:
            tmp = Path(directory) / "report.xlsx"
            export_excel(report, tmp)
            tmp.replace(target)
    return report


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/audit")
def audit(data: dict = Body(...)):
    try:
        return save(reconcile(data))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/audit/files")
async def audit_files(request: Request):
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise HTTPException(415, "Ожидается загрузка документов из формы MarginGuard.")
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Загрузка разрешена только из MarginGuard.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BODY:
            raise HTTPException(413, "Слишком большой объём загрузки.")
        body.extend(chunk)
    try:
        data = json.loads(body)
        return await run_in_threadpool(lambda: save(inspect_upload(data)))
    except (ValueError, RecursionError) as exc:
        raise HTTPException(422, str(exc)[:280]) from exc


@app.get("/reports/{audit_id}")
def get_report(audit_id: str):
    if len(audit_id) != 64 or any(c not in "0123456789abcdef" for c in audit_id):
        raise HTTPException(404)
    file = ROOT / "reports" / (audit_id + ".xlsx")
    if not file.is_file():
        raise HTTPException(404)
    return FileResponse(file, filename="MarginGuard-audit.xlsx", headers={"Cache-Control": "no-store"})


@app.get("/samples/{name}")
def sample(name: str):
    if name not in {f"{kind}.csv" for kind in HEADERS}:
        raise HTTPException(404)
    return FileResponse(EXAMPLES / name, filename=name, media_type="text/csv")


@app.get("/", response_class=HTMLResponse)
def index():
    return HTML

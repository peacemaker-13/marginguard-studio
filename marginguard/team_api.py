"""Loopback-only team pilot. Start with `python -m marginguard.team_cli serve`."""
import base64
import csv
from io import StringIO
import json
from pathlib import Path
import re
import tempfile
from threading import BoundedSemaphore

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .audit import HEADERS, export_excel
from .erp_mapping import convert
from .team_store import Store
from .upload import MAX_BODY, MAX_FILE, inspect_upload

KEY=re.compile(r"[0-9a-f]{64}")
AUTH=HTTPBearer(auto_error=False)
BOOK="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


async def body(request, max_bytes, media_type):
    if request.headers.get("content-type","").split(";",1)[0].strip().lower()!=media_type:
        raise HTTPException(415,"Unsupported content type")
    raw=bytearray()
    async for block in request.stream():
        raw.extend(block)
        if len(raw)>max_bytes:
            raise HTTPException(413,"Input too large")
    if not raw:
        raise HTTPException(422,"Empty input")
    return bytes(raw)


def strict_json(buf):
    def pairs(xs):
        obj=dict(xs)
        if len(obj)!=len(xs):
            raise ValueError("Repeated field")
        return obj
    try:
        return json.loads(buf,object_pairs_hook=pairs)
    except (ValueError,RecursionError) as e:
        raise HTTPException(422,"Invalid JSON") from e


def team_import(payload, cfg, role):
    if not isinstance(payload,dict) or set(payload)!={"mode","files"}:
        raise ValueError("Invalid import")
    mode, files=payload["mode"],payload["files"]
    if mode not in ("standard","mapped") or not isinstance(files,dict):
        raise ValueError("Invalid import mode")
    if role=="importer" and mode!="mapped":
        raise ValueError("Integration key only accepts mapped CSV")
    if mode=="mapped":
        entry=files.get("invoices")
        if cfg is None or not isinstance(entry,dict) or set(entry)!={"name","data"}:
            raise ValueError("Accounting mapping is not configured")
        if not isinstance(entry["name"],str) or not entry["name"].lower().endswith(".csv"):
            raise ValueError("Accounting import requires CSV")
        data=entry["data"]
        if not isinstance(data,str) or len(data)>4*((MAX_FILE+2)//3):
            raise ValueError("Invalid invoice upload")
        rows=convert(base64.b64decode(data,validate=True),cfg)
        out=StringIO(newline="")
        w=csv.DictWriter(out,HEADERS["invoices"],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        files={**files,"invoices":{"name":"normalized.csv","data":base64.b64encode(out.getvalue().encode()).decode()}}
    return inspect_upload(files)


def create_app(root, cfg=None, tessdata_dir=None, demo=False):
    app=FastAPI(title="MarginGuard Team Pilot",docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost"])
    store=Store(root)
    ocr_slot=BoundedSemaphore(1)

    @app.middleware("http")
    async def local_only(req, call_next):
        origin=req.headers.get("origin")
        # No proxy/public mode and no cross-site browser credentials.
        if req.client is None or req.client.host not in ("127.0.0.1","::1"):
            return Response(status_code=403)
        if origin is not None and origin!=f"http://{req.headers.get('host','')}":
            return Response(status_code=403)
        res=await call_next(req)
        res.headers["Cache-Control"]="no-store"
        res.headers["Referrer-Policy"]="no-referrer"
        res.headers["X-Content-Type-Options"]="nosniff"
        res.headers["X-Frame-Options"]="DENY"
        res.headers["Content-Security-Policy"]="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        return res

    def identity(auth:HTTPAuthorizationCredentials|None=Depends(AUTH)):
        principal=store.resolve(auth.credentials) if auth else None
        if principal is None:
            raise HTTPException(401,"Access key required",headers={"WWW-Authenticate":"Bearer"})
        return principal

    def operator(p=Depends(identity)):
        if p[1]!="operator":
            raise HTTPException(403,"Operator key required")
        return p[0]

    def found(space, key):
        data=store.get(space,key) if KEY.fullmatch(key) else None
        if data is None:
            raise HTTPException(404,"Audit not found")
        return data

    @app.get("/",response_class=HTMLResponse)
    def home():
        text=Path(__file__).with_name("team.html").read_text(encoding="utf-8")
        return text.replace("{{DEMO}}","true" if demo else "false")

    @app.get("/demo/{name}")
    def sample(name:str):
        mapping={"orders.csv":"orders.csv","deliveries.csv":"deliveries.csv",
                 "invoices.csv":"invoices.csv","mapped.csv":"accounting/synthetic-ap.csv"}
        if not demo or name not in mapping:
            raise HTTPException(404)
        path=Path(__file__).parent.parent/"examples"/mapping[name]
        return Response(path.read_bytes(),media_type="text/csv")

    @app.get("/studio.css")
    def studio_css():
        return Response(Path(__file__).with_name("studio.css").read_text(encoding="utf-8"),media_type="text/css")

    @app.get("/locale.js")
    def locale_js():
        return Response(Path(__file__).with_name("studio_locale.js").read_text(encoding="utf-8"),media_type="application/javascript")

    @app.get("/app.js")
    def js():
        return Response(Path(__file__).with_name("team_browser.js").read_text(encoding="utf-8"),media_type="application/javascript")

    @app.get("/api/audits")
    def listing(space=Depends(operator)):
        return store.recent(space)

    @app.post("/api/import")
    async def upload(req:Request,p=Depends(identity)):
        parsed=strict_json(await body(req,MAX_BODY,"application/json"))
        try:
            report=await run_in_threadpool(team_import,parsed,cfg,p[1])
        except (ValueError,OverflowError,ArithmeticError,UnicodeError):
            raise HTTPException(422,"Import rejected: check required fields, mapping and format") from None
        created=await run_in_threadpool(store.put,p[0],report)
        out={"audit_id":report["audit_id"],"created":created}
        if p[1]=="operator":
            out["report"]=report
        return out

    @app.get("/api/audits/{key}")
    def details(key:str,space=Depends(operator)):
        return found(space,key)

    @app.get("/api/audits/{key}/xlsx")
    def excel(key:str,space=Depends(operator)):
        data=found(space,key)
        with tempfile.TemporaryDirectory(dir=store.root,prefix=".report-") as f:
            path=Path(f)/"review.xlsx"
            export_excel(data["report"],path)
            return Response(path.read_bytes(),media_type=BOOK,headers={"Content-Disposition":'attachment; filename="MarginGuard-review.xlsx"'})

    @app.patch("/api/audits/{key}/review")
    async def review(key:str,req:Request,space=Depends(operator)):
        data=strict_json(await body(req,256,"application/json"))
        if not isinstance(data,dict) or set(data)!={"state"}:
            raise HTTPException(422,"Choose a review state")
        try:
            done=KEY.fullmatch(key) and await run_in_threadpool(store.review,space,key,data["state"])
        except ValueError:
            raise HTTPException(422,"Unknown review state") from None
        if not done:
            raise HTTPException(404,"Audit not found")
        return {"state":data["state"],"payment_authorized":False}

    @app.delete("/api/audits/{key}")
    def delete(key:str,req:Request,space=Depends(operator)):
        if req.headers.get("x-confirm-audit")!=key:
            raise HTTPException(422,"Confirm the selected audit ID")
        if not KEY.fullmatch(key) or not store.purge(space,key):
            raise HTTPException(404,"Audit not found")
        return Response(status_code=204)

    def draft(raw,ext,language):
        from .ocr_draft import read_image
        from .pdf_draft import read_pdf
        with tempfile.TemporaryDirectory(dir=store.root,prefix=".ocr-") as f:
            file=Path(f)/("scan"+ext)
            file.write_bytes(raw)
            result=(read_pdf if ext==".pdf" else read_image)(file,language,tessdata_dir)
            return result | {"imported":False}

    @app.post("/api/ocr")
    async def ocr(req:Request,language:str="eng",space=Depends(operator)):
        try:
            from PIL import Image
            from .ocr_draft import LANGS, MAX_BYTES
        except ImportError:
            raise HTTPException(503,"Install the local OCR dependencies") from None
        media=req.headers.get("content-type","").split(";",1)[0].strip().lower()
        extension={"application/pdf":".pdf","image/png":".png","image/jpeg":".jpg"}.get(media)
        if extension is None or language not in LANGS:
            raise HTTPException(415,"Use PDF/PNG/JPEG and eng, ell or eng+ell")
        if not ocr_slot.acquire(blocking=False):
            raise HTTPException(429,"Local OCR is busy")
        try:
            raw=await body(req,MAX_BYTES,media)
            try:
                return await run_in_threadpool(draft,raw,extension,language)
            except (OSError,ValueError,ArithmeticError,ImportError,Image.DecompressionBombError):
                raise HTTPException(422,"OCR rejected: check format, limits and local dependencies") from None
        finally:
            ocr_slot.release()

    return app

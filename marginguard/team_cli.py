"""Admin and launcher for the isolated loopback pilot."""
import argparse
import json
import os
from pathlib import Path
import tempfile

import uvicorn
from .team_api import create_app
from .team_store import Store


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    sub=parser.add_subparsers(dest="action",required=True)
    for name in ("issue","revoke"):
        action=sub.add_parser(name)
        action.add_argument("workspace")
        action.add_argument("role",choices=("operator","importer"))
    reap=sub.add_parser("retention",help="Count old audits unless --apply is explicitly supplied")
    reap.add_argument("workspace")
    reap.add_argument("--days",type=int,required=True)
    reap.add_argument("--apply",action="store_true")
    serve=sub.add_parser("serve")
    serve.add_argument("--port",type=int,default=8770)
    serve.add_argument("--mapping",type=Path)
    serve.add_argument("--tessdata-dir",type=Path)
    serve.add_argument("--demo",action="store_true")
    args=parser.parse_args()
    os.umask(0o077)
    args.root.mkdir(mode=0o700,exist_ok=True)
    if args.action=="issue":
        print(Store(args.root).issue(args.workspace,args.role))
        return
    if args.action=="revoke":
        Store(args.root).revoke(args.workspace,args.role)
        return
    if args.action=="retention":
        print(json.dumps({"deleted" if args.apply else "eligible":Store(args.root).aged(args.workspace,args.days,args.apply)}))
        return
    mapping=None
    if args.mapping:
        with args.mapping.open("rb") as f:
            raw=f.read(65_537)
        if len(raw)>65_536: parser.error("Mapping too large")
        mapping=json.loads(raw)
    app=create_app(args.root,mapping,args.tessdata_dir,args.demo)
    with tempfile.TemporaryDirectory(dir=args.root,prefix=".session-") as work:
        # Set once before threads start, so upload and XLSX scratch stay private.
        tempfile.tempdir=work
        uvicorn.run(app,host="127.0.0.1",port=args.port,access_log=False,proxy_headers=False,limit_concurrency=8)
        tempfile.tempdir=None


if __name__=="__main__":
    main()

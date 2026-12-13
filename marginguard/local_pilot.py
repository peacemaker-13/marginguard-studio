"""One-operator offline trial. No HTTP, SQLite, or uploads."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile

from .accounting_csv import convert
from .audit import HEADERS, export_excel, read_rows, reconcile
from .upload import MAX_FILE, MAX_ROWS

RUN_ID = re.compile(r"run-[0-9a-f]{32}")
ARTIFACTS = ("report.xlsx", "events.jsonl")


def _private(path, *, directory):
    metadata = path.lstat()
    right_type = stat.S_ISDIR(metadata.st_mode) if directory else stat.S_ISREG(metadata.st_mode)
    if not right_type or metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
        raise ValueError("pilot path must be private, owned and not a symlink")


def _root(path, *, create=False):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    _private(path, directory=True)
    return path.resolve(strict=True)


def _records(path, kind):
    if path.suffix.lower() != ".csv" or not path.is_file():
        raise ValueError("unsupported input")
    if not 0 < path.stat().st_size <= MAX_FILE:
        raise ValueError("invalid input size")
    if kind == "invoices":
        with path.open("rb") as src:
            return convert(src.read(MAX_FILE + 1))
    rows = read_rows(path, kind)
    if not 0 < len(rows) <= MAX_ROWS:
        raise ValueError("invalid row count")
    return rows


def run(root, sources):
    root = _root(root, create=True)
    # No output directory, log or database is created for rejected input.
    report = reconcile({kind: _records(sources[kind], kind) for kind in HEADERS})
    run_dir = root / ("run-" + secrets.token_hex(16))
    run_dir.mkdir(mode=0o700)
    try:
        # Keep the whole workbook and the minimal event log under the private run directory.
        fd = os.open(run_dir / "report.xlsx", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        # openpyxl stages worksheet XML. Keep its temporary files private too.
        # This is a standalone single-threaded CLI, not an HTTP worker.
        with tempfile.TemporaryDirectory(dir=run_dir, prefix=".work-") as work:
            prior = tempfile.tempdir
            tempfile.tempdir = work
            try:
                export_excel(report, run_dir / "report.xlsx")
            finally:
                tempfile.tempdir = prior
        fd = os.open(run_dir / "events.jsonl", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as log:
            log.write(json.dumps({"event": "completed", "time_utc": datetime.now(timezone.utc).isoformat()}) + "\n")
    except (Exception, KeyboardInterrupt):
        for name in ARTIFACTS:
            (run_dir / name).unlink(missing_ok=True)
        run_dir.rmdir()
        raise
    return run_dir.name


def purge(root, run_id):
    if not RUN_ID.fullmatch(run_id):
        raise ValueError("invalid run ID")
    directory = _root(root) / run_id
    _private(directory, directory=True)
    contents = list(directory.iterdir())
    # Refuse unknown files before changing anything; no recursive removal.
    if any(entry.name not in ARTIFACTS for entry in contents):
        raise ValueError("unexpected files in run")
    for entry in contents:
        _private(entry, directory=False)
    for entry in contents:
        entry.unlink()
    directory.rmdir()


def main():
    parser = argparse.ArgumentParser(description="Offline MarginGuard trial for one OS account")
    parser.add_argument("--root", required=True, type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    audit = sub.add_parser("audit")
    for kind in HEADERS:
        audit.add_argument("--" + kind, required=True, type=Path)
    remove = sub.add_parser("purge")
    remove.add_argument("run_id")
    args = parser.parse_args()
    try:
        if args.action == "audit":
            print(run(args.root, {kind: getattr(args, kind) for kind in HEADERS}))
        else:
            purge(args.root, args.run_id)
            print("Run removed")
    except (ValueError, OSError, ArithmeticError, UnicodeError):
        # Do not log paths, supplier details or fragments of rejected content.
        parser.exit(2, "Pilot operation refused: check private workspace, CSV format and limits.\n")


if __name__ == "__main__":
    main()

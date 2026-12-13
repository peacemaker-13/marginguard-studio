"""Render short local PDFs to an OCR draft. Never imports into an audit."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

from .ocr_draft import LANGS, MAX_BYTES, read_image

MAX_PAGES = 3
TOOLS_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "OMP_THREAD_LIMIT": "2"}


def _process(tool, args, folder, timeout):
    binary = shutil.which(tool)
    if not binary:
        raise ValueError(f"{tool} is required (Poppler)")
    try:
        proc = subprocess.run(
            [binary, *args], cwd=folder, env=TOOLS_ENV, stdin=subprocess.DEVNULL,
            capture_output=True, timeout=timeout, check=True,
        )
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
        raise ValueError("PDF inspection or rendering failed") from exc
    return proc.stdout


def read_pdf(path, language="eng", tessdata_dir=None):
    """Return all pages as drafts, or nothing on failure."""
    path = Path(path)
    if language not in LANGS:
        raise ValueError("Choose eng, ell or eng+ell")
    if path.suffix.lower() != ".pdf":
        raise ValueError("Pass one regular PDF file (not a link)")
    # Open and inspect the same descriptor; never follow a replaced input link
    # or block waiting for a writer on a FIFO.
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        raise ValueError("Pass one readable regular PDF file (not a link)") from exc
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError("Pass one regular PDF file (not a link)")
        payload = source.read(MAX_BYTES + 1)
    if not payload.startswith(b"%PDF-") or len(payload) > MAX_BYTES:
        raise ValueError("Pass a PDF of at most 5 MiB")
    with tempfile.TemporaryDirectory(prefix="mg-pdf-") as folder:
        root = Path(folder)
        (root / "source.pdf").write_bytes(payload)
        info = _process("pdfinfo", ["source.pdf"], folder, 8)
        pages = re.search(rb"(?m)^Pages:\s+([0-9]+)\s*$", info)
        if not pages or len(pages[1]) > 2 or not 1 <= int(pages[1]) <= MAX_PAGES:
            raise ValueError("Only PDFs with one to three pages are supported")
        if not re.search(rb"(?m)^Encrypted:[ \t]+no[ \t]*\r?$", info):
            raise ValueError("Protected PDFs are not supported")
        result = []
        for number in range(1, int(pages[1]) + 1):
            _process("pdftoppm", [
                "-f", str(number), "-l", str(number), "-scale-to", "1800",
                "-gray", "-png", "-singlefile", "source.pdf", "page",
            ], folder, 12)
            image = root / "page.png"
            draft = read_image(image, language, tessdata_dir)
            result.append({"page": number, "lines": draft["lines"]})
            image.unlink()
    return {"draft_only": True, "manual_review_required": True, "language": language, "pages": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf")
    parser.add_argument("--lang", choices=LANGS, default="eng")
    parser.add_argument("--tessdata-dir")
    args = parser.parse_args()
    try:
        report = read_pdf(args.pdf, args.lang, args.tessdata_dir)
    except (OSError, ValueError, UnicodeError):
        parser.exit(2, "PDF OCR refused: check format, limits, readability and local dependencies.\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

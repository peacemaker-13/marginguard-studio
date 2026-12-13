"""Offline OCR draft for human review; deliberately disconnected from audit storage."""
import argparse
from collections import defaultdict
import csv
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 12_000_000
LANGS = ("eng", "ell", "eng+ell")


def collect_lines(tsv):
    lines = defaultdict(list)
    for row in csv.DictReader(StringIO(tsv), delimiter="\t"):
        if row.get("level") != "5" or not (row.get("text") or "").strip():
            continue
        coords = tuple(int(row[k]) for k in ("page_num", "block_num", "par_num", "line_num"))
        # Preserve text, never convert recognized strings into financial numbers.
        lines[coords].append({"text": row["text"].strip(), "confidence": round(float(row["conf"]), 1)})
    return [{"text": " ".join(x["text"] for x in words),
             "review_requested": any(x["confidence"] < 85 or any(c.isdigit() for c in x["text"]) for x in words),
             "words": words} for words in lines.values()]


def read_image(path, language="eng", tessdata_dir=None):
    if language not in LANGS:
        raise ValueError("Choose eng, ell or eng+ell")
    path = Path(path)
    if path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        raise ValueError("Pass one PNG or JPEG")
    if not path.is_file() or not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("Input must be one nonempty image up to 5 MiB")
    binary = shutil.which("tesseract")
    if not binary:
        raise ValueError("Tesseract is not installed")
    with tempfile.TemporaryDirectory(prefix="mg-ocr-") as tmp:
        safe = Path(tmp) / "prepared.png"
        with Image.open(path) as image:
            if image.format not in {"PNG", "JPEG"} or image.width * image.height > MAX_PIXELS or getattr(image, "n_frames", 1) != 1:
                raise ValueError("Input must be a single image up to 12 megapixels")
            ImageOps.exif_transpose(image).convert("L").save(safe)
        argv = [binary, str(safe), "stdout", "-l", language, "--psm", "6"]
        if tessdata_dir is not None:
            argv += ["--tessdata-dir", str(Path(tessdata_dir).resolve(strict=True))]
        argv += ["-c", "tessedit_create_tsv=1"]
        try:
            run = subprocess.run(argv, cwd=tmp, capture_output=True, text=True, timeout=18,
                                 env={"PATH": "/usr/bin:/bin", "OMP_THREAD_LIMIT": "2"})
        except subprocess.TimeoutExpired as exc:
            raise ValueError("OCR exceeded 18 seconds") from exc
        if run.returncode:
            raise ValueError("OCR failed; check the Tesseract language package")
        lines = collect_lines(run.stdout)
        if not lines:
            raise ValueError("No readable text")
    return {"draft_only": True, "manual_review_required": True, "language": language, "lines": lines}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("--lang", choices=LANGS, default="eng")
    parser.add_argument("--tessdata-dir")
    args = parser.parse_args()
    try:
        draft = read_image(args.image, args.lang, args.tessdata_dir)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.exit(2, f"OCR rejected: {exc}\n")
    print(json.dumps(draft, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

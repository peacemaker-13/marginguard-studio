import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from pypdf import PdfWriter

from marginguard.pdf_draft import MAX_BYTES, read_pdf

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "ocr"


class PdfDraftTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "sample.pdf"

    def test_bad_header_large_file_and_link(self):
        for blob in (b"not a pdf", b"%PDF-" + b"\0" * MAX_BYTES):
            self.path.write_bytes(blob)
            with self.assertRaises(ValueError):
                read_pdf(self.path)
        link = self.root / "link.pdf"
        link.symlink_to(self.path)
        with self.assertRaises(ValueError):
            read_pdf(link)

    def test_fifo_rejected_without_waiting_for_a_writer(self):
        os.mkfifo(self.path)
        with self.assertRaisesRegex(ValueError, "regular PDF"):
            read_pdf(self.path)

    @patch("marginguard.pdf_draft.read_image")
    @patch("marginguard.pdf_draft._process", return_value=b"Pages: 4\nEncrypted: no\n")
    def test_page_limit_before_rendering(self, process, ocr):
        self.path.write_bytes(b"%PDF-")
        with self.assertRaisesRegex(ValueError, "one to three"):
            read_pdf(self.path)
        self.assertEqual(process.call_count, 1)
        ocr.assert_not_called()

    @unittest.skipUnless(all(shutil.which(x) for x in ("pdfinfo", "pdftoppm", "tesseract")), "local OCR tools not installed")
    def test_image_only_two_page_pdf_keeps_review_gate(self):
        with Image.open(EXAMPLES / "synthetic-invoice-en.png") as original:
            page = original.convert("RGB")
            page.save(self.path, format="PDF", save_all=True, append_images=[page])
        report = read_pdf(self.path)
        self.assertTrue(report["draft_only"])
        self.assertTrue(report["manual_review_required"])
        self.assertEqual([p["page"] for p in report["pages"]], [1, 2])
        for p in report["pages"]:
            self.assertTrue(any("250.00" in item["text"] and item["review_requested"] for item in p["lines"]))

    @unittest.skipUnless(shutil.which("pdfinfo"), "Poppler is not installed")
    def test_encrypted_pdf_rejected(self):
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.encrypt("fixture")
        writer.write(self.path)
        with self.assertRaises(ValueError):
            read_pdf(self.path)

    @patch("marginguard.pdf_draft.shutil.which", return_value=None)
    def test_missing_local_dependency_has_actionable_error(self, _which):
        self.path.write_bytes(b"%PDF-")
        with self.assertRaisesRegex(ValueError, "pdfinfo is required"):
            read_pdf(self.path)

    @patch("marginguard.pdf_draft.read_image",
           side_effect=[{"lines": [{"text": "first page"}]}, ValueError("No readable text")])
    @patch("marginguard.pdf_draft._process")
    def test_second_page_failure_never_returns_partial_draft(self, process, ocr):
        def fake_process(tool, _args, folder, _timeout):
            if tool == "pdfinfo":
                return b"Pages: 2\nEncrypted: no\n"
            (Path(folder) / "page.png").touch()
        process.side_effect = fake_process
        self.path.write_bytes(b"%PDF-")
        with self.assertRaisesRegex(ValueError, "No readable text"):
            read_pdf(self.path)
        self.assertEqual(ocr.call_count, 2)

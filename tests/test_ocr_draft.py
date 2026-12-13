from pathlib import Path
import tempfile
import unittest
from marginguard.ocr_draft import collect_lines, read_image

HEADER = "level\tpage_num\tblock_num\tpar_num\tline_num\tconf\ttext\n"


class OcrDraftTests(unittest.TestCase):
    def test_numeric_and_low_confidence_need_review(self):
        rows = ("5\t1\t1\t1\t1\t99.5\tTotal\n"
                "5\t1\t1\t1\t1\t95.0\t250.00\n"
                "5\t1\t1\t1\t2\t74.5\tInvoice\n")
        actual = collect_lines(HEADER + rows)
        self.assertEqual(actual[0]["text"], "Total 250.00")
        self.assertTrue(all(x["review_requested"] for x in actual))
        self.assertIsInstance(actual[0]["words"][1]["text"], str)

    def test_no_pdf_or_missing_inputs(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "test.pdf"
            p.write_bytes(b"fixture")
            with self.assertRaisesRegex(ValueError, "PNG or JPEG"):
                read_image(p)
            with self.assertRaisesRegex(ValueError, "nonempty"):
                read_image(Path(t) / "missing.png")

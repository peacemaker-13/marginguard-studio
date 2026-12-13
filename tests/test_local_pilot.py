import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import load_workbook
from marginguard.local_pilot import purge, run

PROJECT = Path(__file__).resolve().parents[1]
DEMO = PROJECT / "examples"
SOURCES = {"orders": DEMO/"orders.csv", "deliveries": DEMO/"deliveries.csv",
           "invoices": DEMO/"accounting"/"synthetic-ap.csv"}


class LocalPilotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "pilot"

    def test_command_end_to_end_permissions_log_and_purge(self):
        cmd = [sys.executable, "-m", "marginguard.local_pilot", "--root", str(self.root)]
        args = [value for kind, file in SOURCES.items() for value in ("--"+kind, str(file))]
        result = subprocess.run(cmd+["audit", *args], cwd=PROJECT, capture_output=True, check=True, text=True)
        run_id = result.stdout.strip()
        directory = self.root / run_id
        for path, required in [(self.root, 0o700), (directory, 0o700),
                               (directory/"report.xlsx", 0o600), (directory/"events.jsonl", 0o600)]:
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), required)
        log = json.loads((directory/"events.jsonl").read_text())
        self.assertEqual(set(log), {"event", "time_utc"})
        self.assertEqual(log["event"], "completed")
        wb = load_workbook(directory/"report.xlsx", read_only=True)
        try:
            self.assertIn(("EUR", 250), list(wb["Summary"].values))
            self.assertEqual(len(list(wb["Review"].values)), 4)
        finally:
            wb.close()
        sibling = self.root / run(self.root, SOURCES)
        subprocess.run(cmd+["purge", run_id], cwd=PROJECT, capture_output=True, check=True)
        self.assertFalse(directory.exists())
        self.assertTrue((sibling/"report.xlsx").is_file())
        self.assertEqual(sorted(p.name for p in sibling.iterdir()), ["events.jsonl", "report.xlsx"])

    def test_shared_and_symlinked_roots_are_refused(self):
        self.root.mkdir()
        self.root.chmod(0o755)
        with self.assertRaises(ValueError):
            run(self.root, SOURCES)
        self.root.chmod(0o700)
        link = self.root.with_name("link")
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            run(link, SOURCES)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_bad_input_and_export_failure_have_no_retained_artifacts(self):
        source = self.root.with_name("reject.csv")
        source.write_bytes(b"SECRET_INVALID_AP\n")
        cmd = [sys.executable, "-m", "marginguard.local_pilot", "--root", str(self.root), "audit"]
        for kind, file in dict(SOURCES, invoices=source).items():
            cmd.extend(["--"+kind, str(file)])
        result = subprocess.run(cmd, cwd=PROJECT, capture_output=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertNotIn(b"SECRET_INVALID_AP", result.stderr)
        self.assertEqual(list(self.root.iterdir()), [])
        def broken_export(_report, destination):
            work = Path(tempfile.tempdir)
            self.assertEqual(work.parent, destination.parent)
            self.assertEqual(stat.S_IMODE(work.stat().st_mode), 0o700)
            (work / "simulated-worksheet.xml").write_text("PRIVATE")
            raise OSError("test failure")

        with patch("marginguard.local_pilot.export_excel", side_effect=broken_export):
            with self.assertRaises(OSError):
                run(self.root, SOURCES)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_purge_refuses_non_run_and_symlinks_without_touching_neighbor(self):
        run_id = run(self.root, SOURCES)
        directory = self.root / run_id
        sentinel = self.root.with_name("outside")
        sentinel.write_text("KEEP")
        (directory/"events.jsonl").unlink()
        (directory/"events.jsonl").symlink_to(sentinel)
        with self.assertRaises(ValueError):
            purge(self.root, run_id)
        with self.assertRaises(ValueError):
            purge(self.root, "../" + run_id)
        self.assertEqual(sentinel.read_text(), "KEEP")
        self.assertTrue((directory/"report.xlsx").is_file())

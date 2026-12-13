from pathlib import Path
import tempfile
import unittest

from marginguard.local_pilot import purge
from marginguard.pilot_demo import demo


class PilotDemoTests(unittest.TestCase):
    def test_generated_demo_is_reviewable_and_purgeable(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "pilot"
            result = demo(root)
            self.assertTrue(result["synthetic"])
            self.assertEqual(result["findings"], 3)
            self.assertEqual(result["potential_discrepancy_not_savings"], {"EUR": "250.00"})
            self.assertTrue(Path(result["report"]).is_file())
            purge(root, result["run_id"])
            self.assertEqual(list(root.iterdir()), [])

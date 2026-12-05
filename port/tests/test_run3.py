import tempfile
import unittest
from pathlib import Path
from unittest import mock

from shark_port.run3 import latest_log, run_cycle

GOOD = """uid=0(root) gid=0(root) context=u:r:ksu:s0
Enforcing
KernelSU module loaded
exploit exit=0
RESULT=SUCCESS
"""


class Run3Tests(unittest.TestCase):
    def test_latest_log(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.txt").write_text("a", encoding="utf-8")
            (root / "b.txt").write_text("b", encoding="utf-8")
            import os
            os.utime(root / "a.txt", (1, 1))
            os.utime(root / "b.txt", (2, 2))
            self.assertEqual(latest_log(root).name, "b.txt")

    def test_three_good_boots(self):
        def fake_pull(package, out, serial):
            target = Path(out)
            target.mkdir(parents=True, exist_ok=True)
            (target / "log.txt").write_text(GOOD, encoding="utf-8")
            return "pulled"

        with tempfile.TemporaryDirectory() as td, mock.patch("shark_port.run3.adb.pull_logs", side_effect=fake_pull):
            report = run_cycle(td, input_fn=lambda _: "")
            self.assertTrue(report["three_of_three"])
            self.assertEqual(len(report["boots"]), 3)
            self.assertTrue((Path(td) / "3x-report.json").exists())


if __name__ == "__main__":
    unittest.main()

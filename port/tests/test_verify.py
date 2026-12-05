import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from shark_port.verify import check_log, verify_logs

GOOD = """16:35:39  uid=0(root) gid=0(root) groups=0(root) context=u:r:ksu:s0
16:35:39  Enforcing
KernelSU module loaded
exploit exit=0
RESULT=SUCCESS
EXIT=0
"""

BAD = GOOD.replace("RESULT=SUCCESS", "RESULT=FAIL")


class VerifyTests(unittest.TestCase):
    def test_good_log(self):
        result = check_log(GOOD)
        self.assertTrue(result["ok"])
        self.assertEqual(result["failed"], [])

    def test_bad_log(self):
        result = check_log(BAD)
        self.assertFalse(result["ok"])
        self.assertIn("result_success", result["failed"])

    def test_three_of_three(self):
        with TemporaryDirectory() as td:
            paths = []
            for i in range(3):
                path = Path(td) / f"{i}.txt"
                path.write_text(GOOD, encoding="utf-8")
                paths.append(str(path))
            report = verify_logs(paths)
        self.assertTrue(report["three_of_three"])
        self.assertEqual(report["valid"], 3)


if __name__ == "__main__":
    unittest.main()

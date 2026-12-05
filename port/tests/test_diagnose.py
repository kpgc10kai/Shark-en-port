import tempfile
import unittest
from pathlib import Path

from shark_port.diagnose import classify_reboot_reason, diagnose

GOOD = """uid=0(root) context=u:r:ksu:s0
Enforcing
KernelSU module loaded
exploit exit=0
RESULT=SUCCESS
"""

SELINUX_FAIL = """[-] stage selinux failed
plant1 burst missed
exploit exit=13
RESULT=FAIL
"""

FAKE_CRED_FAIL = """[-] stage fake_cred failed
exploit exit=13
RESULT=FAIL
"""


class DiagnoseTests(unittest.TestCase):
    def _run(self, *texts):
        with tempfile.TemporaryDirectory() as td:
            paths = []
            for i, text in enumerate(texts):
                path = Path(td) / f"{i}.log"
                path.write_text(text, encoding="utf-8")
                paths.append(str(path))
            return diagnose(paths)

    def test_reboot_reason_classification(self):
        self.assertEqual(classify_reboot_reason("reboot,opex_incremental_disable"), "oplus-ota")
        self.assertEqual(classify_reboot_reason("reboot,shell"), "root-shell")
        self.assertEqual(classify_reboot_reason("watchdog"), "kernel")

    def test_success_and_burst_is_runtime_unstable(self):
        report = self._run(GOOD, SELINUX_FAIL)
        self.assertEqual(report["classification"], "runtime-unstable")
        self.assertIn("do not edit", report["action"])

    def test_single_failing_stage(self):
        report = self._run(SELINUX_FAIL, SELINUX_FAIL)
        self.assertEqual(report["classification"], "profile-suspect")
        self.assertIn("selinux_state", report["fields"])

    def test_multiple_failing_stages(self):
        report = self._run(SELINUX_FAIL, FAKE_CRED_FAIL)
        self.assertEqual(report["classification"], "boot-or-layout-suspect")


if __name__ == "__main__":
    unittest.main()

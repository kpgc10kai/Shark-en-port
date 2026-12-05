import tempfile
import unittest
from pathlib import Path

from shark_port.pipeline import apply_mapping, classify

BASE = {
    "engine": "k61258",
    "profile": {
        "timer_site": "0x10",
        "timer_low21": "0x10",
        "copy_low21": "0x20",
        "selinux_state": "0x30",
        "panic_on_warn": "0x40",
        "root_user": "0x50",
        "init_user_ns": "0x60",
        "init_ucounts": "0x70",
        "init_groups": "0x80",
        "task_cred": "0x900",
        "cred_uid": "0x8",
        "k_itimer_it": "0x78",
    },
}


def _profile(**changes):
    profile = {**BASE, "kernel": "6.12.58-test", "profile": dict(BASE["profile"])}
    profile["profile"].update(changes)
    return profile


class PipelineTests(unittest.TestCase):
    def test_exact(self):
        result = classify(_profile(), BASE)
        self.assertEqual(result["classification"], "exact")

    def test_same_layout(self):
        result = classify(_profile(timer_site="0x99"), BASE)
        self.assertEqual(result["classification"], "same-layout")
        self.assertIn("timer_site", result["differences"])

    def test_different_layout(self):
        result = classify(_profile(task_cred="0xa00"), BASE)
        self.assertEqual(result["classification"], "different-layout")

    def test_apply_mapping(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            path = repo / "app/app/src/main/java/com/shark/kty/MainActivity.kt"
            path.parent.mkdir(parents=True)
            path.write_text(
                "private val PROFILE_BY_RELEASE: Map<String, ExploitKind> = mapOf(\n"
                '    "a" to ExploitKind.CVE61258,\n'
                ")\n",
                encoding="utf-8",
            )
            result = apply_mapping(repo, _profile())
            self.assertEqual(result, "mapping added")
            text = path.read_text(encoding="utf-8")
            self.assertIn('"6.12.58-test" to ExploitKind.CVE61258', text)


if __name__ == "__main__":
    unittest.main()

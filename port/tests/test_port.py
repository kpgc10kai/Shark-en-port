import json
import tempfile
import unittest
from pathlib import Path

from shark_port.port import choose_baseline, next_command


def _profile(engine="k61269", kernel="6.12.69-test"):
    return {
        "engine": engine,
        "kernel": kernel,
        "boot_sha256": "A" * 64,
        "profile": {
            "timer_site": 0x10,
            "timer_low21": 0x20,
            "copy_low21": 0x30,
            "selinux_state": 0x40,
            "panic_on_warn": 0x50,
            "root_user": 0x60,
            "init_user_ns": 0x70,
            "init_ucounts": 0x80,
            "init_groups": 0x90,
            "task_cred": 0x900,
            "cred_uid": 0x8,
            "k_itimer_it": 0x78,
        },
        "sites": {},
    }


class PortTests(unittest.TestCase):
    def test_choose_exact_kernel(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base = _profile(kernel="6.12.69-test")
            (root / "a.json").write_text(json.dumps({**base, "kernel": "6.12.69-test", "boot_sha256": "A" * 64}), encoding="utf-8")
            (root / "b.json").write_text(json.dumps({**base, "kernel": "6.12.69-other", "boot_sha256": "B" * 64}), encoding="utf-8")
            chosen = choose_baseline(_profile(), root)
        self.assertEqual(chosen.name, "a.json")

    def test_new_profile_next_native(self):
        report = {"classification": "new-profile", "engine": "k61269"}
        command = next_command(report, "boot.img", None, "/repo")
        self.assertIn("--no-baseline", command)
        self.assertIn("--apply-native", command)

    def test_new_profile_next_k61157(self):
        report = {"classification": "new-profile", "engine": "k61157"}
        command = next_command(report, "boot.img", None, "/repo")
        self.assertIn("k61157-snippet", command)

    def test_exact_next(self):
        report = {"classification": "exact", "engine": "k61269"}
        command = next_command(report, "boot.img", Path("base.json"), "/repo")
        self.assertIn("--apply", command)
        self.assertNotIn("--apply-native", command)

    def test_exact_next_when_mapped(self):
        import tempfile
        from pathlib import Path as P
        with tempfile.TemporaryDirectory() as td:
            path = P(td) / "app/app/src/main/java/com/shark/kty/MainActivity.kt"
            path.parent.mkdir(parents=True)
            path.write_text('"6.12.69-test" to ExploitKind.CVE61269,', encoding="utf-8")
            command = next_command(
                {"classification": "exact", "engine": "k61269", "kernel": "6.12.69-test"},
                "boot.img", Path("base.json"), td,
            )
        self.assertIn("--build", command)
        self.assertNotIn("--apply", command)

    def test_same_layout_next(self):
        report = {"classification": "same-layout", "engine": "k61269"}
        command = next_command(report, "boot.img", Path("base.json"), "/repo")
        self.assertIn("--apply-native", command)

    def test_same_layout_manual_engine(self):
        report = {"classification": "same-layout", "engine": "k61157"}
        command = next_command(report, "boot.img", Path("base.json"), "/repo")
        self.assertIn("k61157-snippet", command)


if __name__ == "__main__":
    unittest.main()


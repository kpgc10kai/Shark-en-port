import tempfile
import unittest
from pathlib import Path

from shark_port.native import NativePatchError, add_native_profile, preview


def _profile():
    return {
        "engine": "k61269",
        "kernel": "6.12.69-test",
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
        },
    }


SOURCE = """struct k61269_profile {
    const char *release;
    unsigned long long timer_site;
};

static const struct k61269_profile k61269_profiles[] = {
    {
        "6.12.69-existing",
        0x1ULL, 0x2ULL, 0x3ULL,
    },
};
"""


class NativePatchTests(unittest.TestCase):
    def test_adds_entry_before_table_end(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "exploit/src/K61269_plant.c"
            path.parent.mkdir(parents=True)
            path.write_text(SOURCE, encoding="utf-8")
            result = add_native_profile(td, _profile())
            self.assertEqual(result, "native profile added")
            text = path.read_text(encoding="utf-8")
            self.assertIn('"6.12.69-test"', text)
            self.assertIn("0x10ULL", text)
            self.assertLess(text.index('"6.12.69-test"'), text.rindex("\n};"))

    def test_adds_k66118_entry(self):
        profile = _profile()
        profile["engine"] = "k66118"
        profile["profile"]["task_cred"] = 0x820
        source = """static const struct k66118_profile k66118_profiles[] = {
    {
        "existing",
    },
};
"""
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "exploit/src/K66118_plant.c"
            path.parent.mkdir(parents=True)
            path.write_text(source, encoding="utf-8")
            self.assertEqual(add_native_profile(td, profile), "native profile added")
            text = path.read_text(encoding="utf-8")
            self.assertIn("K66118_FLAG_RELIABILITY", text)
            self.assertIn("0x820ULL", text)

    def test_adds_k61821_entry(self):
        profile = _profile()
        profile["engine"] = "k61821"
        profile["profile"] = {
            "timer_link": 0x1, "rb_alloc_link": 0x2, "selinux_link": 0x3,
            "user_ns_link": 0x4, "root_user_link": 0x5, "groups_link": 0x6,
            "ucounts_link": 0x7, "task_link": 0x8, "task_bytes": 5248,
        }
        source = """static const struct kernel_build kernel_builds[] = {
    {
        "existing",
    },
};
"""
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "exploit/src/K61821_plant.c"
            path.parent.mkdir(parents=True)
            path.write_text(source, encoding="utf-8")
            self.assertEqual(add_native_profile(td, profile), "native profile added")
            self.assertIn("UINT64_C(0x1)", path.read_text(encoding="utf-8"))

    def test_preview_does_not_write(self):
        block = preview(_profile())
        self.assertIn('"6.12.69-test"', block)
        self.assertIn("0x10ULL", block)

    def test_backup_created(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "exploit/src/K61269_plant.c"
            path.parent.mkdir(parents=True)
            path.write_text(SOURCE, encoding="utf-8")
            add_native_profile(td, _profile(), backup=True)
            self.assertTrue(path.with_name(path.name + ".shark-port.bak").exists())

    def test_unsupported_engine(self):
        profile = _profile()
        profile["engine"] = "k61157"
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(NativePatchError):
                add_native_profile(td, profile)


if __name__ == "__main__":
    unittest.main()


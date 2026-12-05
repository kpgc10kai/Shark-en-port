import tempfile
import unittest
from pathlib import Path

from shark_port.native import NativePatchError, add_native_profile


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

    def test_unsupported_engine(self):
        profile = _profile()
        profile["engine"] = "k66118"
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(NativePatchError):
                add_native_profile(td, profile)


if __name__ == "__main__":
    unittest.main()


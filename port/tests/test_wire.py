import unittest

from shark_port.wire import to_wire


class WireTests(unittest.TestCase):
    def test_converts_large_ints_to_hex(self):
        value = {"schema": 1, "profile": {"timer_site": 0xFFFFFFC080517744}, "ok": True}
        wired = to_wire(value)
        self.assertEqual(wired["schema"], 1)
        self.assertEqual(wired["profile"]["timer_site"], "0xffffffc080517744")
        self.assertIs(wired["ok"], True)

    def test_preserves_strings_and_lists(self):
        wired = to_wire({"name": "boot", "sites": [1, 2]})
        self.assertEqual(wired["name"], "boot")
        self.assertEqual(wired["sites"], ["0x1", "0x2"])


if __name__ == "__main__":
    unittest.main()

import unittest

from shark_port.compare import compare


class CompareTests(unittest.TestCase):
    def test_matches_hex_strings(self) -> None:
        profile = {"engine": "k61258", "kernel": "k", "profile": {"timer_site": 0x1234}}
        baseline = {"engine": "k61258", "kernel": "k", "profile": {"timer_site": "0x1234"}}
        self.assertEqual(compare(profile, baseline), [])

    def test_reports_mismatch(self) -> None:
        profile = {"engine": "k61258", "kernel": "k", "profile": {"timer_site": 0x1234}}
        baseline = {"engine": "k61258", "kernel": "k", "profile": {"timer_site": "0x5678"}}
        errors = compare(profile, baseline)
        self.assertEqual(len(errors), 1)
        self.assertIn("timer_site", errors[0])


if __name__ == "__main__":
    unittest.main()

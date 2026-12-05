import unittest

from shark_port.support import render, title

REPORT = {
    "device": "Test device",
    "kernel": "6.6.118-test",
    "engine": "k66118",
    "boot_sha256": "A" * 64,
    "image_sha256": "B" * 64,
    "classification": "new-profile",
    "baseline": None,
    "recommended_action": "No baseline.",
    "next": "shark-port pipeline boot.img --no-baseline --apply-native",
    "differences": {},
}


class SupportTests(unittest.TestCase):
    def test_title_and_report(self):
        text = render(REPORT, model="CPH2649", build="CPH2649_17.0.0.102", ota="https://example.invalid/ota.zip")
        self.assertIn("[Port] CPH2649", title(REPORT, "CPH2649"))
        self.assertIn("Owner porting request", text)
        self.assertIn("boot SHA-256", text)
        self.assertIn("https://example.invalid/ota.zip", text)
        self.assertIn("Diagnostic report", text)


if __name__ == "__main__":
    unittest.main()

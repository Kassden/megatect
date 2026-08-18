from __future__ import annotations

import unittest

from tests.helpers import FIXTURES, read_json


class FixtureIntegrityTests(unittest.TestCase):
    def test_fixture_expected_metadata_is_present(self) -> None:
        names = {
            "product-web",
            "python-cli",
            "rust-worker",
            "keyword-false-positive",
            "conflicting-canonical-docs",
            "stale-architecture",
            "minimal-library",
        }
        self.assertEqual(names, {path.name for path in FIXTURES.iterdir() if path.is_dir()})
        for name in names:
            expected = read_json(FIXTURES / name / "expected.json")
            self.assertIsInstance(expected, dict)

    def test_fixtures_do_not_contain_obvious_secrets(self) -> None:
        forbidden = ("sk_live_", "-----BEGIN", "password=", "PRIVATE KEY")
        for path in FIXTURES.rglob("*"):
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="ignore")
                for marker in forbidden:
                    self.assertNotIn(marker, text, path)

    def test_product_web_has_accepted_and_rejected_adrs(self) -> None:
        accepted = (FIXTURES / "product-web" / "docs" / "adr" / "0001-modular-monolith.md").read_text(encoding="utf-8")
        rejected = (FIXTURES / "product-web" / "docs" / "adr" / "0002-reject-microservices.md").read_text(encoding="utf-8")
        self.assertIn("Accepted", accepted)
        self.assertIn("Rejected", rejected)


if __name__ == "__main__":
    unittest.main()

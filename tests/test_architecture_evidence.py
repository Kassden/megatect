from __future__ import annotations

import unittest

from scripts import architecture_evidence as evidence


class ArchitectureEvidenceTests(unittest.TestCase):
    def test_record_has_stable_confidence_and_deduped_sources(self) -> None:
        record = evidence.record(
            "stripe integration",
            "integration",
            "confirmed",
            [evidence.source("package.json", "manifest", "stripe"), evidence.source("package.json", "manifest", "stripe")],
        )
        self.assertEqual(1, len(record["sources"]))
        self.assertGreaterEqual(record["confidence"], 0.95)

    def test_invalid_status_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evidence.record("claim", "category", "true")

    def test_secret_payload_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evidence.record("claim", "category", "confirmed", [evidence.source(".env", "config", "password=secret")])

    def test_legacy_record_parse_adds_missing_fields(self) -> None:
        record = evidence.parse_record({"claim": "redis", "category": "integration", "status": "mentioned"})
        self.assertEqual([], record["sources"])
        self.assertEqual(0.2, record["confidence"])


if __name__ == "__main__":
    unittest.main()

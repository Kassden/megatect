from __future__ import annotations

import sys
import unittest

from tests.helpers import SCRIPTS, fixture_path

sys.path.insert(0, str(SCRIPTS))
import architecture_inventory as inventory  # noqa: E402
import architecture_pattern_fit as pattern_fit  # noqa: E402


class ArchitecturePatternFitTests(unittest.TestCase):
    def test_keyword_only_integrations_do_not_fit_event_driven(self) -> None:
        inv = inventory.detect(fixture_path("keyword-false-positive"))
        patterns = pattern_fit.classify(inv, {"risk_tier": "low", "systems": 1})
        self.assertEqual("needs-evidence", patterns["event-driven"]["fit"])
        self.assertTrue(patterns["event-driven"]["counter_evidence"])
        self.assertIn("two or more worker", patterns["event-driven"]["missing_evidence"][0])

    def test_pattern_records_are_advisory_and_additive(self) -> None:
        inv = inventory.detect(fixture_path("product-web"))
        patterns = pattern_fit.classify(inv, {"risk_tier": "low", "systems": 2})
        for info in patterns.values():
            self.assertIn("fit", info)
            self.assertIn("reason", info)
            self.assertIn("confidence", info)
            self.assertIn("evidence", info)
            self.assertIn("missing_evidence", info)
            self.assertIn("advisory", info)

    def test_microservices_require_operational_evidence(self) -> None:
        inv = inventory.detect(fixture_path("product-web"))
        patterns = pattern_fit.classify(inv, {"risk_tier": "high", "systems": 8})
        self.assertEqual("avoid-for-now", patterns["microservices"]["fit"])
        self.assertIn("independent deployment evidence", patterns["microservices"]["missing_evidence"])


if __name__ == "__main__":
    unittest.main()

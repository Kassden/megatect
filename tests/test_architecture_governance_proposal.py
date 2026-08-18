from __future__ import annotations

import sys
import unittest

from tests.helpers import SCRIPTS, fixture_path

sys.path.insert(0, str(SCRIPTS))
import architecture_governance_proposal as governance  # noqa: E402
import architecture_inventory as inventory  # noqa: E402


class ArchitectureGovernanceProposalTests(unittest.TestCase):
    def test_python_repo_does_not_receive_typescript_prescriptions(self) -> None:
        repo = fixture_path("python-cli")
        text = governance.build(repo, {}, {"risk_tier": "low"}, {}, inventory.detect(repo))
        self.assertIn("Detected stacks", text)
        self.assertIn("Python CLI entry points", text)
        self.assertNotIn("index.ts", text)
        self.assertNotIn("src/systems/<capability>", text)

    def test_next_repo_mentions_route_handlers_from_evidence(self) -> None:
        repo = fixture_path("product-web")
        text = governance.build(repo, {}, {"risk_tier": "low"}, {}, inventory.detect(repo))
        self.assertIn("Next.js route handlers", text)
        self.assertIn("proposal, not canonical policy", text)

    def test_minimal_repo_gets_python_convention_without_typescript(self) -> None:
        repo = fixture_path("minimal-library")
        text = governance.build(repo, {}, {"risk_tier": "low"}, {}, {"stacks": []})
        self.assertIn("Python behavior", text)
        self.assertNotIn("index.ts", text)


if __name__ == "__main__":
    unittest.main()

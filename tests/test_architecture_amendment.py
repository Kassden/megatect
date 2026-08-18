from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SCRIPTS, fixture_path, run_cli

sys.path.insert(0, str(SCRIPTS))
import architecture_amendment as amendment  # noqa: E402
import architecture_canonical_sources as canonical_sources  # noqa: E402
import architecture_inventory as inventory  # noqa: E402


class ArchitectureAmendmentTests(unittest.TestCase):
    def test_proposal_is_non_destructive_and_cites_target(self) -> None:
        repo = fixture_path("product-web")
        canonical = canonical_sources.discover(repo)
        data = amendment.propose(repo, canonical, inventory.detect(repo), {"systems": {"app": []}}, {})
        text = amendment.render_markdown(data)
        self.assertIn("proposal, not canonical policy", text)
        self.assertIn("ARCHITECTURE.md", text)
        self.assertTrue(data["amendments"][0]["source_hash"])

    def test_conflicting_sources_require_human_decision(self) -> None:
        repo = fixture_path("conflicting-canonical-docs")
        data = amendment.propose(repo, canonical_sources.discover(repo), inventory.detect(repo), {}, {})
        self.assertEqual("blocked-by-human-decision", data["status"])
        self.assertTrue(data["contradictions"])

    def test_cli_writes_json_and_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            json_out = Path(tmp) / "amendment.json"
            md_out = Path(tmp) / "amendment.md"
            run_cli([
                sys.executable,
                str(SCRIPTS / "architecture_amendment.py"),
                str(fixture_path("product-web")),
                "--json-out",
                str(json_out),
                "--md-out",
                str(md_out),
            ])
            self.assertTrue(json_out.exists())
            self.assertIn("Architecture Amendment Proposal", md_out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

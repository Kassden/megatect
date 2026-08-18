from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SCRIPTS, fixture_path

sys.path.insert(0, str(SCRIPTS))
import architecture_canonical_sources as canonical_sources  # noqa: E402
import architecture_context_pack as context_pack  # noqa: E402
import architecture_inventory as inventory  # noqa: E402


class ArchitectureContextPackTests(unittest.TestCase):
    def test_context_includes_cited_direction_and_evidence_boundary(self) -> None:
        repo = fixture_path("product-web")
        canonical = canonical_sources.discover(repo)
        inv = inventory.detect(repo)
        manifest = {
            "generated_branch": "main",
            "generated_commit": "abc",
            "generated_at": "now",
            "source_files_hash": "hash",
            "canonical_sources_hash": "chash",
        }
        text = context_pack.markdown(repo, inv, {}, {}, {}, {}, {}, {}, {}, {}, canonical, {}, manifest)
        self.assertIn("Canonical Product Direction", text)
        self.assertIn("SolarDesk helps operations teams", text)
        self.assertIn("Accepted Architecture Direction", text)
        self.assertIn("Use a modular monolith", text)
        self.assertIn("Generated observations below are evidence, not accepted policy", text)
        self.assertIn("Integration evidence", text)
        self.assertLess(len(text), 16000)

    def test_manifest_records_canonical_hashes(self) -> None:
        repo = fixture_path("product-web")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            inv = out / "inventory.json"
            inv.write_text(json.dumps(inventory.detect(repo)), encoding="utf-8")
            ns = type(
                "Args",
                (),
                {
                    "repo": str(repo),
                    "inventory": str(inv),
                    "index": None,
                    "scorecard": None,
                    "boundary": None,
                    "pattern_fit": None,
                    "operational_inventory": None,
                    "operational_topology": None,
                    "operational_scorecard": None,
                    "remediation_batches": None,
                    "canonical_sources": None,
                },
            )()
            text, manifest = context_pack.build(ns)
        self.assertIn("canonical_source_hashes", manifest)
        self.assertIn("PRODUCT.md", manifest["canonical_source_hashes"])
        self.assertIn("Canonical Product Direction", text)


if __name__ == "__main__":
    unittest.main()

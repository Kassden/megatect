from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SCRIPTS, TempRepo

sys.path.insert(0, str(SCRIPTS))
import architecture_context_check as context_check  # noqa: E402
import architecture_context_pack as context_pack  # noqa: E402
import architecture_inventory as inventory  # noqa: E402


class ArchitectureContextCheckTests(unittest.TestCase):
    def build_manifest(self, repo: Path) -> dict:
        ns = type(
            "Args",
            (),
            {
                "repo": str(repo),
                "inventory": None,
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
        _, manifest = context_pack.build(ns)
        return manifest

    def test_canonical_source_mutation_requires_full_refresh_without_git(self) -> None:
        with TempRepo("stale-architecture") as repo:
            manifest = self.build_manifest(repo.path)
            arch = repo.path / "ARCHITECTURE.md"
            arch.write_text(arch.read_text(encoding="utf-8") + "\n## Direction Update\n\nUse a modular monolith with explicit adapters.\n", encoding="utf-8")
            result = context_check.classify(repo.path, manifest)
        self.assertEqual("needs-full-refresh", result["state"])
        self.assertIn("ARCHITECTURE.md", result["changed_canonical_sources"])

    def test_old_manifest_gets_upgrade_guidance(self) -> None:
        with TempRepo("minimal-library") as repo:
            result = context_check.classify(repo.path, {"generated_commit": "unknown", "source_files_hash": "x"})
        self.assertEqual("needs-light-refresh", result["state"])
        self.assertIn("lacks canonical source hashes", result["reasons"][0])

    def test_generated_artifacts_do_not_self_invalidate(self) -> None:
        self.assertTrue(context_check.is_generated_architecture_artifact("docs/architecture/CONTEXT.md"))
        self.assertTrue(context_check.is_generated_architecture_artifact("docs/architecture-graphs/architecture-index.json"))
        self.assertFalse(context_check.is_generated_architecture_artifact("ARCHITECTURE.md"))

    def test_manifest_can_be_serialized_after_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, TempRepo("product-web") as repo:
            inv = Path(tmp) / "inventory.json"
            inv.write_text(json.dumps(inventory.detect(repo.path)), encoding="utf-8")
            manifest = self.build_manifest(repo.path)
        self.assertIn("canonical_source_hashes", manifest)


if __name__ == "__main__":
    unittest.main()

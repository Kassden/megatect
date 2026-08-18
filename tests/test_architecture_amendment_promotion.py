from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SCRIPTS, TempRepo, read_json, run_cli

sys.path.insert(0, str(SCRIPTS))
import architecture_amendment as amendment  # noqa: E402
import architecture_canonical_sources as canonical_sources  # noqa: E402
import architecture_inventory as inventory  # noqa: E402


class ArchitectureAmendmentPromotionTests(unittest.TestCase):
    def proposal(self, repo: Path) -> dict:
        return amendment.propose(repo, canonical_sources.discover(repo), inventory.detect(repo), {}, {})

    def test_dry_run_produces_patch_without_writing(self) -> None:
        with TempRepo("product-web") as repo:
            data = self.proposal(repo.path)
            item = data["amendments"][0]
            before = (repo.path / "ARCHITECTURE.md").read_text(encoding="utf-8")
            result = amendment.promote(repo.path, data, "ARCHITECTURE.md", item["source_hash"], dry_run=True)
            after = (repo.path / "ARCHITECTURE.md").read_text(encoding="utf-8")
        self.assertFalse(result["written"])
        self.assertIn("Megatect Evidence Refresh", result["patch_preview"])
        self.assertEqual(before, after)

    def test_write_requires_matching_source_hash_and_readback(self) -> None:
        with TempRepo("product-web") as repo:
            data = self.proposal(repo.path)
            item = data["amendments"][0]
            result = amendment.promote(repo.path, data, "ARCHITECTURE.md", item["source_hash"], dry_run=False)
            text = (repo.path / "ARCHITECTURE.md").read_text(encoding="utf-8")
        self.assertTrue(result["written"])
        self.assertTrue(result["readback_verified"])
        self.assertIn("Megatect Evidence Refresh", text)

    def test_stale_hash_rejected(self) -> None:
        with TempRepo("product-web") as repo:
            data = self.proposal(repo.path)
            with self.assertRaises(ValueError):
                amendment.promote(repo.path, data, "ARCHITECTURE.md", "stale", dry_run=False)

    def test_unresolved_decision_rejected(self) -> None:
        with TempRepo("conflicting-canonical-docs") as repo:
            data = self.proposal(repo.path)
            with self.assertRaises(ValueError):
                amendment.promote(repo.path, data, "ARCHITECTURE.md", data["amendments"][0]["source_hash"], dry_run=True)

    def test_cli_promotion_dry_run_readback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, TempRepo("product-web") as repo:
            proposal = Path(tmp) / "proposal.json"
            data = self.proposal(repo.path)
            proposal.write_text(__import__("json").dumps(data), encoding="utf-8")
            item = data["amendments"][0]
            proc = run_cli([
                sys.executable,
                str(SCRIPTS / "architecture_amendment.py"),
                str(repo.path),
                "--promote",
                "--promotion-input",
                str(proposal),
                "--target",
                "ARCHITECTURE.md",
                "--expected-source-hash",
                item["source_hash"],
            ])
            result = __import__("json").loads(proc.stdout)
        self.assertFalse(result["written"])
        self.assertIn("patch_preview", result)


if __name__ == "__main__":
    unittest.main()

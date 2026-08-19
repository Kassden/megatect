from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT, SCRIPTS, TempRepo, read_json, run_cli

sys.path.insert(0, str(SCRIPTS))
import architecture_context_check as context_check  # noqa: E402
import architecture_inventory as inventory  # noqa: E402


class ArmageddonTests(unittest.TestCase):
    def test_self_repo_detector_vocabulary_is_not_confirmed_integration(self) -> None:
        data = inventory.detect(ROOT)
        confirmed = set(data["integrations"])
        self.assertNotIn("openai", confirmed)
        self.assertNotIn("stripe", confirmed)
        self.assertNotIn("supabase", confirmed)
        self.assertFalse(any(path.startswith("tests/fixtures/") for path in data["workers"]))

    def test_keyword_fixture_mentions_stay_non_authoritative_after_bootstrap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "architecture"
            graphs = Path(tmp) / "graphs"
            run_cli([sys.executable, str(SCRIPTS / "architecture_context_bootstrap.py"), str(ROOT / "tests/fixtures/repos/keyword-false-positive"), "--out", str(out), "--graphs-out", str(graphs)])
            inventory_json = read_json(out / "inventory.json")
            pattern = read_json(out / "pattern-fit.json")
        self.assertEqual([], inventory_json["integrations"])
        self.assertEqual("needs-evidence", pattern["patterns"]["event-driven"]["fit"])

    def test_corrupt_manifest_fails_clearly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, TempRepo("minimal-library") as repo:
            manifest = Path(tmp) / "context-manifest.json"
            manifest.write_text("{not-json", encoding="utf-8")
            proc = run_cli([sys.executable, str(SCRIPTS / "architecture_context_check.py"), str(repo.path), "--manifest", str(manifest)], check=False)
        self.assertNotEqual(0, proc.returncode)

    def test_generated_output_path_is_not_drift_input(self) -> None:
        self.assertTrue(context_check.is_generated_architecture_artifact("docs/architecture/canonical-sources.json"))
        self.assertFalse(context_check.is_generated_architecture_artifact("docs/product.md"))

    def test_invalid_promotion_target_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, TempRepo("product-web") as repo:
            proposal = Path(tmp) / "proposal.json"
            run_cli([sys.executable, str(SCRIPTS / "architecture_amendment.py"), str(repo.path), "--json-out", str(proposal), "--md-out", str(Path(tmp) / "proposal.md")])
            data = read_json(proposal)
            item = data["amendments"][0]
            proc = run_cli([
                sys.executable,
                str(SCRIPTS / "architecture_amendment.py"),
                str(repo.path),
                "--promote",
                "--promotion-input",
                str(proposal),
                "--target",
                "docs/architecture/CONTEXT.md",
                "--expected-source-hash",
                item["source_hash"],
            ], check=False)
        self.assertEqual(2, proc.returncode)
        self.assertIn("not allowlisted", proc.stderr)


if __name__ == "__main__":
    unittest.main()

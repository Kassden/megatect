from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SCRIPTS, TempRepo, read_json, run_cli


class EndToEndContextTests(unittest.TestCase):
    def test_bootstrap_mutation_freshness_regeneration_and_readback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, TempRepo("product-web") as repo:
            out = Path(tmp) / "architecture"
            graphs = Path(tmp) / "graphs"
            run_cli([sys.executable, str(SCRIPTS / "architecture_context_bootstrap.py"), str(repo.path), "--out", str(out), "--graphs-out", str(graphs)])
            context = (out / "CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("SolarDesk helps operations teams", context)
            self.assertIn("Use a modular monolith", context)
            manifest = read_json(out / "context-manifest.json")
            self.assertIn("canonical_source_hashes", manifest)
            canonical = read_json(out / "canonical-sources.json")
            self.assertIn("PRODUCT.md", [item["path"] for item in canonical["sources"]])
            pattern = read_json(out / "pattern-fit.json")
            self.assertIn("advisory", pattern)

            arch = repo.path / "ARCHITECTURE.md"
            arch.write_text(arch.read_text(encoding="utf-8") + "\n## New Decision\n\nUse adapter contracts for billing exports.\n", encoding="utf-8")
            stale = run_cli([
                sys.executable,
                str(SCRIPTS / "architecture_context_check.py"),
                str(repo.path),
                "--manifest",
                str(out / "context-manifest.json"),
            ], check=False)
            self.assertEqual(2, stale.returncode)
            self.assertIn("needs-full-refresh", stale.stdout)
            self.assertIn("canonical product or architecture sources changed", stale.stdout)

            run_cli([sys.executable, str(SCRIPTS / "architecture_context_bootstrap.py"), str(repo.path), "--out", str(out), "--graphs-out", str(graphs)])
            regenerated = (out / "CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("Use adapter contracts for billing exports", regenerated)
            self.assertNotEqual(manifest["canonical_source_hashes"]["ARCHITECTURE.md"], read_json(out / "context-manifest.json")["canonical_source_hashes"]["ARCHITECTURE.md"])

    def test_repeat_bootstrap_is_deterministic_except_manifest_time_and_versions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, TempRepo("minimal-library") as repo:
            out = Path(tmp) / "architecture"
            graphs = Path(tmp) / "graphs"
            run_cli([sys.executable, str(SCRIPTS / "architecture_context_bootstrap.py"), str(repo.path), "--out", str(out), "--graphs-out", str(graphs)])
            context_1 = (out / "CONTEXT.md").read_text(encoding="utf-8")
            canonical_1 = (out / "canonical-sources.json").read_text(encoding="utf-8")
            run_cli([sys.executable, str(SCRIPTS / "architecture_context_bootstrap.py"), str(repo.path), "--out", str(out), "--graphs-out", str(graphs)])
            self.assertEqual(context_1, (out / "CONTEXT.md").read_text(encoding="utf-8"))
            self.assertEqual(canonical_1, (out / "canonical-sources.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SCRIPTS, fixture_path, read_json, run_cli


class ContextBootstrapTests(unittest.TestCase):
    def test_bootstrap_creates_canonical_artifacts_and_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "architecture"
            graphs = Path(tmp) / "graphs"
            proc = run_cli([
                sys.executable,
                str(SCRIPTS / "architecture_context_bootstrap.py"),
                str(fixture_path("product-web")),
                "--out",
                str(out),
                "--graphs-out",
                str(graphs),
            ])
            self.assertIn("canonical context ready", proc.stdout)
            self.assertTrue((out / "canonical-sources.json").exists())
            self.assertTrue((out / "CONTEXT.md").exists())
            context = (out / "CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("SolarDesk helps operations teams", context)
            manifest = read_json(out / "context-manifest.json")
            self.assertIn("canonical_source_hashes", manifest)
            canonical = read_json(out / "canonical-sources.json")
            self.assertIn("PRODUCT.md", [item["path"] for item in canonical["sources"]])

    def test_bootstrap_works_with_spaces_in_output_path(self) -> None:
        with tempfile.TemporaryDirectory(prefix="megatect space ") as tmp:
            out = Path(tmp) / "arch out"
            graphs = Path(tmp) / "graphs out"
            run_cli([
                sys.executable,
                str(SCRIPTS / "architecture_context_bootstrap.py"),
                str(fixture_path("minimal-library")),
                "--out",
                str(out),
                "--graphs-out",
                str(graphs),
            ])
            self.assertTrue((out / "canonical-sources.json").exists())


if __name__ == "__main__":
    unittest.main()

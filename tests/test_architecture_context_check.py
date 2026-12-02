from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SCRIPTS, TempRepo, run_cli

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

    def regenerate(self, repo: Path, output: str = "docs/architecture", graphs: str = "docs/architecture-graphs") -> dict:
        out = repo / output
        graph_dir = repo / graphs
        out.mkdir(parents=True, exist_ok=True)
        graph_dir.mkdir(parents=True, exist_ok=True)
        # Exercise actual writes, including changed generated artifact content.
        inv = out / "inventory.json"
        inv.write_text(json.dumps({"root": str(repo), "files": 1}), encoding="utf-8")
        index = graph_dir / "architecture-index.json"
        index.write_text(json.dumps({"root": str(repo), "cycles": []}), encoding="utf-8")
        run_cli([sys.executable, str(SCRIPTS / "architecture_context_pack.py"), "--repo", str(repo),
                 "--inventory", str(inv), "--index", str(index), "--out", str(out / "CONTEXT.md"),
                 "--manifest", str(out / "context-manifest.json"),
                 "--generated-output-dir", str(out), "--generated-output-dir", str(graph_dir)])
        return json.loads((out / "context-manifest.json").read_text())

    def test_actual_regeneration_is_fresh_default_and_custom_paths(self) -> None:
        for output, graphs in [("docs/architecture", "docs/architecture-graphs"), ("analysis/custom", "generated/graphs")]:
            with self.subTest(output=output), TempRepo("minimal-library") as repo:
                first = self.regenerate(repo.path, output, graphs)
                self.assertEqual("fresh", context_check.classify(repo.path, first)["state"])
                second = self.regenerate(repo.path, output, graphs)
                self.assertEqual(first["source_files_hash"], second["source_files_hash"])
                self.assertEqual("fresh", context_check.classify(repo.path, second)["state"])
                (repo.path / graphs / "architecture-index.json").write_text('{"cycles": [["changed"]]}')
                self.assertEqual("fresh", context_check.classify(repo.path, second)["state"])

    def test_standalone_custom_outputs_infer_generated_companions(self) -> None:
        with TempRepo("minimal-library") as repo:
            custom = repo.path / "custom"
            custom.mkdir()
            (custom / "operational-inventory.md").write_text("# Generated operational inventory")
            (custom / "operational-topology.md").write_text("# Generated topology")
            for _ in range(2):
                run_cli([sys.executable, str(SCRIPTS / "architecture_context_pack.py"), "--repo", str(repo.path),
                         "--out", str(custom / "CONTEXT.md"), "--manifest", str(custom / "context-manifest.json")])
                baseline = json.loads((custom / "context-manifest.json").read_text())
                self.assertEqual("fresh", context_check.classify(repo.path, baseline)["state"])
                (custom / "operational-inventory.md").write_text("# Changed generated observation")
                self.assertEqual("fresh", context_check.classify(repo.path, baseline)["state"])

    def test_no_git_source_add_modify_delete_are_stale(self) -> None:
        with TempRepo("minimal-library") as repo:
            source = repo.path / "new.py"
            source.write_text("value = 1")
            baseline = self.regenerate(repo.path)
            source.write_text("value = 2")
            self.assertEqual("needs-light-refresh", context_check.classify(repo.path, baseline)["state"])
            baseline = self.regenerate(repo.path)
            source.unlink()
            self.assertEqual("needs-full-refresh", context_check.classify(repo.path, baseline)["state"])
            baseline = self.regenerate(repo.path)
            source.write_text("value = 3")
            self.assertEqual("needs-full-refresh", context_check.classify(repo.path, baseline)["state"])

    def test_authored_docs_and_policy_in_output_dirs_are_not_hidden(self) -> None:
        with TempRepo("minimal-library") as repo:
            baseline = self.regenerate(repo.path, "custom", "custom-graphs")
            for name in ["docs/architecture/AGENT_ARCHITECTURE_GUIDE.md", "docs/architecture/policy.json",
                         "custom/ARCHITECTURE.md", "custom/policy.json", "custom-graphs/notes.md"]:
                with self.subTest(path=name):
                    path = repo.path / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("{}" if path.suffix == ".json" else "# Accepted architecture policy")
                    self.assertNotEqual("fresh", context_check.classify(repo.path, baseline)["state"])
                    path.unlink()

    def test_git_generated_outputs_do_not_count_as_drift(self) -> None:
        with TempRepo("minimal-library") as repo:
            run_cli(["git", "init", str(repo.path)])
            baseline = self.regenerate(repo.path, "custom", "graphs")
            self.assertEqual("fresh", context_check.classify(repo.path, baseline)["state"])

    def test_bootstrap_twice_custom_outputs_and_graph_options(self) -> None:
        with TempRepo("minimal-library") as repo:
            policy = repo.path / "analysis-config.json"
            policy.write_text('{"module_groups": {"library": ["*.py"]}}')
            hashes = []
            for _ in range(2):
                run_cli([sys.executable, str(SCRIPTS / "architecture_context_bootstrap.py"), str(repo.path),
                         "--out", "custom/reports", "--graphs-out", "custom/graphs", "--max-cycles", "3",
                         "--max-cycle-length", "7", "--cycle-work-limit", "1000", "--analysis-config", str(policy)])
                manifest = json.loads((repo.path / "custom/reports/context-manifest.json").read_text())
                hashes.append(manifest["source_files_hash"])
                self.assertEqual("fresh", context_check.classify(repo.path, manifest)["state"])
                index = json.loads((repo.path / "custom/graphs/architecture-index.json").read_text())
                self.assertEqual(3, index["cycle_analysis"]["max_cycles"])
                self.assertEqual(7, index["cycle_analysis"]["max_length"])
                self.assertEqual(1000, index["cycle_analysis"]["work_limit"])
            self.assertEqual(hashes[0], hashes[1])

    def test_context_preserves_cycle_uncertainty_and_dispositions(self) -> None:
        with TempRepo("minimal-library") as repo:
            out = repo.path / "docs/architecture"
            self.regenerate(repo.path)
            index = repo.path / "docs/architecture-graphs/architecture-index.json"
            index.write_text(json.dumps({"cycles": [["a", "b"]], "cycle_analysis": {
                "reported_count": 1, "total_count": None, "complete": False, "truncated": True,
                "max_cycles": 1, "max_length": 12, "lower_bound": 2, "work_limit": 20, "work_used": 20,
                "reasons": ["work limit"]}, "coverage": {"complete": False, "unresolved_imports": [{"specifier": "missing"}], "parse_errors": [], "limitations": ["regex"]}}))
            boundary = out / "boundary-report.json"
            boundary.write_text(json.dumps({"findings": {"confirmed_policy_violations": [{"type": "forbidden"}],
                "investigation_candidates": [{"type": "deep_import"}], "false_positives": [],
                "incomplete_analysis": [{"reason": "unresolved"}]}}))
            operational = out / "operational-inventory.json"
            operational.write_text('{"runtime_units": [{"name": "worker"}]}')
            run_cli([sys.executable, str(SCRIPTS / "architecture_context_pack.py"), "--repo", str(repo.path)])
            text = (out / "CONTEXT.md").read_text()
            for value in ["total: unknown", '"truncated": true', "unresolved_imports", "missing", "max_length",
                          "confirmed_policy_violations: 1", "investigation_candidates: 1", "false_positives: 0",
                          "incomplete_analysis: 1", "Static declarations only", "not verified running", "heuristic prioritization"]:
                self.assertIn(value, text)
            self.assertNotIn("- Cycles: 1", text)
            self.assertIn("unknown (legacy or absent method)", text)

    def test_manifest_can_be_serialized_after_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, TempRepo("product-web") as repo:
            inv = Path(tmp) / "inventory.json"
            inv.write_text(json.dumps(inventory.detect(repo.path)), encoding="utf-8")
            manifest = self.build_manifest(repo.path)
        self.assertIn("canonical_source_hashes", manifest)


if __name__ == "__main__":
    unittest.main()

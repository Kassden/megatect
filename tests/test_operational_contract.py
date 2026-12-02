"""Operational reports must preserve the boundary between declarations and health."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import architecture_operational_inventory as inventory
import architecture_operational_scorecard as scorecard
import architecture_operational_topology as topology


class OperationalContractTests(unittest.TestCase):
    def fixture(self, root: Path) -> None:
        (root / "package.json").write_text(json.dumps({"scripts": {"start": "node server.js"}, "dependencies": {"postgres": "1"}}))
        (root / ".env.example").write_text("DATABASE_URL=postgres://same-secret\nPOSTGRES_URL=postgres://same-secret\nQUEUE_URL=queue-secret\n")
        (root / "server.js").write_text("const db = process.env.DATABASE_URL; const other = process.env.POSTGRES_URL;\n")

    def assert_candidates(self, data: dict, field: str) -> None:
        self.assertEqual(data["confirmed_policy_violations"], [])
        self.assertEqual(data["false_positives"], [])
        self.assertEqual(data["investigation_candidates"], data[field])
        for item in data[field]:
            self.assertEqual(item["disposition"], "investigation_candidate")
            self.assertEqual(item["production_status"], "unverified")

    def test_package_imports_work_in_isolated_python(self):
        import subprocess
        import sys
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,'-c','from scripts import architecture_operational_inventory, architecture_operational_topology, architecture_operational_scorecard'],cwd=root,text=True,capture_output=True)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_multiple_db_keys_are_ambiguity_not_critical_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            inv = inventory.detect(root)
            top = topology.build(inv, {})
            report = scorecard.score(inv, top)
        self.assert_candidates(report, "findings")
        db = [item for item in report["findings"] if item["category"] == "operational.backing_service_mismatch"]
        self.assertEqual(len(db), 1)
        self.assertEqual(db[0]["severity"], "moderate")
        self.assertIn("duplicate databases unverified", db[0]["evidence"])
        self.assertNotIn("same-secret", json.dumps(inv))
        for key in ("runtime_units", "backing_services", "env_keys"):
            self.assertTrue(inv[key])
            for record in inv[key]:
                self.assertEqual(record["evidence_type"], "static_declaration")
                self.assertEqual(record["runtime_status"], "unverified")
        self.assertTrue(all(item["evidence_type"] == "static_inference" for item in top["edges"]))

    def test_empty_local_probe_cannot_prove_production_absence(self) -> None:
        inv = {"runtime_units": [{"id": "script:start", "source": "package.json"}]}
        no_probe = topology.build(inv, {})
        self.assertFalse(any(item["category"] == "operational.runtime_unit_not_observed" for item in no_probe["mismatches"]))
        top = topology.build(inv, {"probes_requested": {"local_processes": True}, "local_processes": []})
        self.assert_candidates(top, "mismatches")
        absent = next(item for item in top["mismatches"] if item["category"] == "operational.runtime_unit_not_observed")
        self.assertIn("production absence is not established", absent["evidence"])
        report = scorecard.score(inv, top)
        self.assert_candidates(report, "findings")
        copied = next(item for item in report["findings"] if item["category"] == absent["category"])
        self.assertEqual(copied["evidence_type"], "bounded_local_probe_absence")
        observed = topology.build(inv, {"local_processes": [{"pid": "42", "command": "node server.js"}]})
        self.assertEqual(observed["views"]["live_processes"][0]["evidence_scope"], "supplied_local_process_probe")
        self.assertEqual(observed["views"]["live_processes"][0]["production_status"], "unverified")

    def test_truncation_exclusions_and_upstream_methodology_survive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            (root / "server.js").write_text("x" * inventory.TEXT_LIMIT + "\nconst hidden = process.env.REDIS_URL;\nhealth\n")
            (root / "README.md").write_text("const ignored = process.env.INFLUX_URL; health")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "worker.js").write_text("const excluded = process.env.S3_URL;")
            inv = inventory.detect(root)
            self.assertNotIn("REDIS_URL", {item["key"] for item in inv["env_keys"]})
            self.assertNotIn("INFLUX_URL", {item["key"] for item in inv["env_keys"]})
            self.assertIn("README.md", inv["scan_coverage"]["text_excluded_files"])
            self.assertTrue(any(item["reason"] == "text_truncated" for item in inv["limitations"]))
            self.assertIn("node_modules", inv["methodology"]["exclusions"]["directories"])
            top = topology.build(inv, {})
            report = scorecard.score(inv, top)
            for data, render in ((inv, inventory.markdown), (top, topology.markdown), (report, scorecard.markdown)):
                self.assertEqual(data["completeness"], "incomplete")
                self.assertIn("Methodology and completeness", render(data))
                self.assertIn("80000", json.dumps(data))
                self.assertIn("text_truncated", render(data))
                self.assertIn("regex", render(data).lower())
                self.assertTrue(data["incomplete_analysis"])

    def test_mermaid_limit_disclosed_without_losing_json_edges(self) -> None:
        inv = {"env_keys": [{"key": f"DATABASE_{i}_URL", "class": "database", "source": ".env.example"} for i in range(121)]}
        top = topology.build(inv, {})
        self.assertEqual(len(top["edges"]), 121)
        self.assertEqual(top["limits"]["omitted_edges"], 1)
        self.assertEqual(topology.mermaid(top).count(" -->|"), 120)
        self.assertIn("omitted: 1", topology.mermaid(top))
        self.assertIn("mermaid_edges_truncated", topology.markdown(top))
        self.assertIn("mermaid_edge_cap", scorecard.markdown(scorecard.score(inv, top)))
        exact = topology.build({"env_keys": inv["env_keys"][:120]}, {})
        self.assertEqual(exact["limits"]["omitted_edges"], 0)
        self.assertFalse(any(item["reason"] == "mermaid_edges_truncated" for item in exact["limitations"]))

    def test_score_math_thresholds_and_heuristic_semantics(self) -> None:
        report = scorecard.score({"runtime_units": [{"id": "script:start"}]}, {})
        self.assertEqual(report["risk_points"], 6)  # moderate telemetry + high deployment candidate
        self.assertEqual(report["risk_tier"], "moderate")
        self.assertEqual(report["score_model"]["weights"], {"critical": 8, "high": 4, "moderate": 2, "low": 1})
        self.assertEqual(sum(item["points"] for item in report["score_model"]["contributions"]), report["risk_points"])
        self.assertFalse(report["score_model"]["verified_defect_score"])
        for points, expected in ((2, "low"), (3, "moderate"), (7, "moderate"), (8, "high"), (15, "high"), (16, "systemic")):
            mismatches = [{"category": f"test.{i}", "severity": "low", "evidence": str(i)} for i in range(points)]
            result = scorecard.score({}, {"mismatches": mismatches})
            self.assertEqual(result["risk_tier"], expected)
            self.assertEqual(result["risk_points"], points)
        md = scorecard.markdown(report)
        self.assertIn("Structural heuristic", md)
        self.assertIn('"thresholds"', md)
        self.assertIn("contribution=", md)

    def test_missing_inputs_and_invalid_package_do_not_certify_health(self) -> None:
        report = scorecard.score({}, {})
        self.assertEqual(report["risk_points"], 0)
        self.assertEqual(report["completeness"], "incomplete")
        self.assertIn("production health remains unverified", scorecard.markdown(report))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text("{broken")
            inv = inventory.detect(root)
            self.assertTrue(any(item["reason"] == "package_json_unreadable_invalid_or_empty" for item in inv["limitations"]))
            (root / "package.json").write_text('{"scripts": []}')
            inv = inventory.detect(root)
            self.assertTrue(any(item["reason"] == "unsupported_package_scripts" for item in inv["limitations"]))

    def test_shared_contract_is_optional_at_import_and_call_time(self) -> None:
        spec = importlib.util.spec_from_file_location("standalone_operational_inventory", SCRIPTS / "architecture_operational_inventory.py")
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"architecture_report": None}):
            spec.loader.exec_module(module)
            report = module.report_metadata("test", {}, {}, incomplete=["bounded"], findings=[{"disposition": "investigation_candidate"}])
        self.assertEqual(report["completeness"], "incomplete")
        self.assertEqual(len(report["investigation_candidates"]), 1)

    def test_cli_json_and_markdown_readback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            self.fixture(root)
            out = Path(tmp) / "outputs"
            inv_path, top_path, score_path = [out / f"{name}.json" for name in ("inventory", "topology", "score")]
            commands = [
                ["architecture_operational_inventory.py", str(root), "--out", str(inv_path)],
                ["architecture_operational_topology.py", "--operational-inventory", str(inv_path), "--out", str(top_path), "--mmd-out", str(out / "topology.mmd")],
                ["architecture_operational_scorecard.py", "--operational-inventory", str(inv_path), "--topology", str(top_path), "--json-out", str(score_path), "--md-out", str(out / "score.md")],
            ]
            for command in commands:
                proc = subprocess.run([sys.executable, str(SCRIPTS / command[0]), *command[1:]], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stderr)
            for path in (inv_path, top_path, score_path):
                data = json.loads(path.read_text())
                md = path.with_suffix(".md").read_text()
                for key in ("scanner", "scope", "algorithm", "exclusions", "limits", "completeness"):
                    self.assertIn(key, data)
                    self.assertIn(key, md)
                self.assertEqual(data["confirmed_policy_violations"], [])
                self.assertIn("unverified", md)
            self.assertIn("Static inferred", (out / "topology.mmd").read_text())


if __name__ == "__main__":
    unittest.main()

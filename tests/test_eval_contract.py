from __future__ import annotations

import unittest

from tests.helpers import ROOT, read_json


class EvalContractTests(unittest.TestCase):
    def test_eval_schema_has_required_cases_and_assertions(self) -> None:
        data = read_json(ROOT / "evals" / "evals.json")
        self.assertEqual(1, data["schema_version"])
        evals = data["evals"]
        self.assertGreaterEqual(len(evals), 4)
        ids = {item["id"] for item in evals}
        self.assertIn("false-integration-challenge", ids)
        self.assertIn("stale-architecture-renewal", ids)
        for item in evals:
            self.assertIn("fixture", item)
            self.assertIn("prompt", item)
            self.assertGreaterEqual(len(item.get("assertions", [])), 3)

    def test_readme_documents_baseline_procedure(self) -> None:
        text = (ROOT / "evals" / "README.md").read_text(encoding="utf-8")
        self.assertIn("baseline", text.lower())
        self.assertIn("observable", text.lower())


if __name__ == "__main__":
    unittest.main()

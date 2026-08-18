from __future__ import annotations

import sys
import unittest

from tests.helpers import SCRIPTS, fixture_path, read_json, run_cli

sys.path.insert(0, str(SCRIPTS))
import architecture_canonical_sources as canonical_sources  # noqa: E402


class CanonicalSourceTests(unittest.TestCase):
    def test_product_web_sources_and_adr_status(self) -> None:
        data = canonical_sources.discover(fixture_path("product-web"))
        by_path = {item["path"]: item for item in data["sources"]}
        self.assertEqual("canonical", by_path["PRODUCT.md"]["authority"])
        self.assertEqual("canonical", by_path["ARCHITECTURE.md"]["authority"])
        self.assertEqual("accepted-decision", by_path["docs/adr/0001-modular-monolith.md"]["authority"])
        self.assertEqual("supporting", by_path["docs/adr/0002-reject-microservices.md"]["authority"])

    def test_generated_outputs_are_excluded(self) -> None:
        data = canonical_sources.discover(fixture_path("minimal-library"))
        self.assertNotIn("docs/architecture/CONTEXT.md", [item["path"] for item in data["sources"]])

    def test_conflicts_are_candidates_not_resolved(self) -> None:
        data = canonical_sources.discover(fixture_path("conflicting-canonical-docs"))
        self.assertTrue(data["conflicts"])
        self.assertEqual("candidate", data["conflicts"][0]["status"])

    def test_cli_help_invalid_and_repeated_output(self) -> None:
        help_proc = run_cli([sys.executable, str(SCRIPTS / "architecture_canonical_sources.py"), "--help"])
        self.assertIn("Discover canonical", help_proc.stdout)
        bad_proc = run_cli([sys.executable, str(SCRIPTS / "architecture_canonical_sources.py"), "/no/such/repo"], check=False)
        self.assertEqual(2, bad_proc.returncode)
        out = fixture_path("product-web") / "docs" / "architecture" / "canonical-sources-test.json"
        try:
            run_cli([sys.executable, str(SCRIPTS / "architecture_canonical_sources.py"), str(fixture_path("product-web")), "--out", str(out)])
            first = read_json(out)
            run_cli([sys.executable, str(SCRIPTS / "architecture_canonical_sources.py"), str(fixture_path("product-web")), "--out", str(out)])
            second = read_json(out)
            self.assertEqual(first, second)
        finally:
            if out.exists():
                out.unlink()


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import sys
import unittest

from tests.helpers import SCRIPTS, fixture_path

sys.path.insert(0, str(SCRIPTS))
import architecture_inventory as inventory  # noqa: E402


class ArchitectureInventoryTests(unittest.TestCase):
    def test_manifest_and_imports_confirm_integrations(self) -> None:
        data = inventory.detect(fixture_path("product-web"))
        self.assertEqual(["stripe", "supabase"], data["integrations"])
        statuses = {item["claim"]: item["status"] for item in data["integration_evidence"]}
        self.assertEqual("confirmed", statuses["stripe"])
        self.assertEqual("confirmed", statuses["supabase"])

    def test_keyword_only_mentions_are_not_runtime_integrations(self) -> None:
        data = inventory.detect(fixture_path("keyword-false-positive"))
        self.assertEqual([], data["integrations"])
        statuses = {item["claim"]: item["status"] for item in data["integration_evidence"]}
        self.assertEqual("mentioned", statuses["openai"])
        self.assertEqual("mentioned", statuses["stripe"])

    def test_canonical_sources_are_embedded_additively(self) -> None:
        data = inventory.detect(fixture_path("product-web"))
        self.assertIn("canonical_sources", data)
        paths = [item["path"] for item in data["canonical_sources"]["sources"]]
        self.assertIn("PRODUCT.md", paths)
        self.assertIn("ARCHITECTURE.md", paths)

    def test_legacy_keys_remain_available(self) -> None:
        data = inventory.detect(fixture_path("python-cli"))
        for key in ("root", "files", "stacks", "entrypoints", "api_routes", "workers", "schemas", "configs", "docs", "integrations"):
            self.assertIn(key, data)


if __name__ == "__main__":
    unittest.main()

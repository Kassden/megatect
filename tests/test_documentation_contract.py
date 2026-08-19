from __future__ import annotations

import unittest

from tests.helpers import ROOT


class DocumentationContractTests(unittest.TestCase):
    def test_skill_documents_canonical_context_and_amendments(self) -> None:
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("architecture_canonical_sources.py", text)
        self.assertIn("CONTEXT.md", text)
        self.assertIn("cache, not canonical policy", text)
        self.assertIn("architecture_amendment.py", text)

    def test_readme_documents_commands_and_guarded_promotion(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("canonical-sources.json", text)
        self.assertIn("architecture_amendment.py", text)
        self.assertIn("--expected-source-hash", text)
        self.assertIn("--write", text)


if __name__ == "__main__":
    unittest.main()

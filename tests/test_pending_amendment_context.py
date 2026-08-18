from __future__ import annotations

import sys
import unittest

from tests.helpers import SCRIPTS, fixture_path

sys.path.insert(0, str(SCRIPTS))
import architecture_canonical_sources as canonical_sources  # noqa: E402
import architecture_context_pack as context_pack  # noqa: E402
import architecture_inventory as inventory  # noqa: E402


class PendingAmendmentContextTests(unittest.TestCase):
    def test_context_labels_pending_amendment_without_promotion(self) -> None:
        repo = fixture_path("product-web")
        manifest = {
            "generated_branch": "main",
            "generated_commit": "abc",
            "generated_at": "now",
            "source_files_hash": "hash",
            "canonical_sources_hash": "chash",
        }
        text = context_pack.markdown(
            repo,
            inventory.detect(repo),
            {},
            {},
            {},
            {},
            {},
            {},
            {},
            {},
            canonical_sources.discover(repo),
            {"status": "proposal-ready", "amendments": [{"id": "refresh"}]},
            manifest,
        )
        self.assertIn("Pending architecture amendment proposal", text)
        self.assertIn("Generated observations below are evidence, not accepted policy", text)


if __name__ == "__main__":
    unittest.main()

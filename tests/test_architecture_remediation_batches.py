from __future__ import annotations

import unittest

from scripts import architecture_remediation_batches as remediation


class ArchitectureRemediationBatchesTests(unittest.TestCase):
    def test_pending_amendment_becomes_architecture_drift_batch(self) -> None:
        batches = remediation.build({}, {}, {}, {"status": "proposal-ready", "amendments": [{"id": "x"}], "contradictions": []})
        self.assertEqual("architecture-drift", batches[0]["kind"])
        self.assertEqual("architecture-amendment-review", batches[0]["id"])

    def test_unresolved_amendment_is_high_severity(self) -> None:
        batches = remediation.build({}, {}, {}, {"status": "blocked-by-human-decision", "amendments": [{"id": "x"}], "contradictions": [{"id": "c"}]})
        self.assertEqual("high", batches[0]["severity"])


if __name__ == "__main__":
    unittest.main()

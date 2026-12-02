from __future__ import annotations
import json
import sys
import tempfile
import unittest
from pathlib import Path

class ReportPipelineTests(unittest.TestCase):
    def test_all_pipeline_reports_preserve_evidence_contract(self):
        from tests.helpers import TempRepo, run_cli, SCRIPTS
        with tempfile.TemporaryDirectory() as tmp, TempRepo('product-web') as repo:
            out=Path(tmp)/'architecture'; graphs=Path(tmp)/'graphs'
            run_cli([sys.executable,str(SCRIPTS/'architecture_context_bootstrap.py'),str(repo.path),'--out',str(out),'--graphs-out',str(graphs),'--max-cycles','1','--max-cycle-length','2'])
            names=['inventory','boundary-report','scorecard','pattern-fit','operational-inventory','operational-topology','operational-scorecard','architecture-amendment','remediation-batches']
            for name in names:
                report=json.loads((out/(name+'.json')).read_text())
                self.assertIn('methodology',report,name)
                method=report['methodology']
                for field in ['scope','algorithm','exclusions','limits','completeness']:
                    self.assertIn(field,method,name)
                buckets=report.get('findings') if isinstance(report.get('findings'),dict) else report
                for bucket in ['confirmed_policy_violations','investigation_candidates','false_positives','incomplete_analysis']:
                    self.assertIsInstance(buckets[bucket],list,(name,bucket))
                self.assertTrue(buckets['incomplete_analysis'],name)
            context=(out/'CONTEXT.md').read_text()
            self.assertIn('total:',context)
            self.assertIn('not verified running',context)
            self.assertIn('confirmed_policy_violations',context)
            self.assertIn('score_model',context)
            boundary=json.loads((out/'boundary-report.json').read_text())
            self.assertEqual([],boundary['violations'])


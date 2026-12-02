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
            pattern=json.loads((out/'pattern-fit.json').read_text())
            self.assertEqual(len(pattern['patterns']),len(pattern['findings']['investigation_candidates']))
            boundary=json.loads((out/'boundary-report.json').read_text())
            self.assertEqual([],boundary['violations'])


    def test_custom_output_regeneration_does_not_feed_scanners(self):
        from tests.helpers import run_cli, SCRIPTS
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'src').mkdir()
            (root/'src/app.ts').write_text("export const app=1;")
            (root/'ARCHITECTURE.md').write_text('# Architecture\n\n## Direction\nModular monolith.\n')
            out=root/'custom/reports';graphs=root/'custom/graphs'
            cmd=[sys.executable,str(SCRIPTS/'architecture_context_bootstrap.py'),str(root),'--out',str(out),'--graphs-out',str(graphs)]
            run_cli(cmd)
            inv1=json.loads((out/'inventory.json').read_text())
            canonical1=json.loads((out/'canonical-sources.json').read_text())
            op1=json.loads((out/'operational-inventory.json').read_text())
            run_cli(cmd)
            inv2=json.loads((out/'inventory.json').read_text())
            canonical2=json.loads((out/'canonical-sources.json').read_text())
            self.assertEqual(inv1['files'],inv2['files'])
            op2=json.loads((out/'operational-inventory.json').read_text())
            self.assertEqual(op1['scan_coverage'],op2['scan_coverage'])
            self.assertEqual(op1['backing_services'],op2['backing_services'])
            self.assertEqual(op1['runtime_units'],op2['runtime_units'])
            self.assertEqual(canonical1,canonical2)
            self.assertEqual([],canonical2['conflicts'])
            self.assertEqual(0,len(json.loads((out/'architecture-amendment.json').read_text())['contradictions']))
            self.assertLess((out/'CONTEXT.md').stat().st_size,150000)
            authored=out/'architecture-direction.md';authored.write_text('# Architecture\n\n## Direction\nAuthored direction.\n')
            run_cli(cmd)
            canonical3=json.loads((out/'canonical-sources.json').read_text())
            self.assertIn('custom/reports/architecture-direction.md',[s['path'] for s in canonical3['sources']])
            self.assertTrue(canonical3['conflicts'])

    def test_nested_metadata_is_compacted_and_omissions_disclosed(self):
        from scripts import architecture_context_pack as pack
        report={'methodology':{'scope':{'coverage':{'files':['a'*100]*100000}}},'findings':{'confirmed_policy_violations':[],'investigation_candidates':[{'items':['x'*10000]*10000}],'false_positives':[],'incomplete_analysis':[]}}
        lines=[];pack.report_context(lines,'Synthetic',report)
        text='\n'.join(lines)
        self.assertLess(len(text),15000)
        self.assertIn('Compacted view',text)
        self.assertIn('source_report_required',text)

    def test_batch_disposition_covers_omitted_candidates(self):
        from scripts import architecture_remediation_batches as remediation
        confirmed=[{'type':'cycle','disposition':'confirmed_policy_violation'} for _ in range(50)]
        candidate={'type':'cycle','disposition':'investigation_candidate'}
        batch=remediation.build({}, {'violations':confirmed,'findings':{'investigation_candidates':[candidate]}},{})[0]
        self.assertEqual('investigation_candidate',batch['disposition'])
        self.assertEqual(51,batch['evidence_count'])
        self.assertEqual(50,len(batch['items']))
        self.assertTrue(batch['item_sampling']['limited'])

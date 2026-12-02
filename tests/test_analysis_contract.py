from __future__ import annotations
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from scripts import architecture_diagrams as graph
from scripts import architecture_scorecard as scorecard

class AnalysisContractTests(unittest.TestCase):
    def test_cap_has_witness_and_never_total(self):
        edges={(f'a{i:03}',f'b{i:03}') for i in range(51)}|{(f'b{i:03}',f'a{i:03}') for i in range(51)}
        capped=graph.cycle_search(edges)
        self.assertEqual(50,capped['reported_count'])
        self.assertTrue(capped['truncated'])
        self.assertIsNone(capped['total_count'])
        self.assertEqual(51,capped['lower_bound'])
        full=graph.cycle_search(edges,max_cycles=51)
        self.assertFalse(full['truncated'])
        self.assertTrue(full['complete'])
        self.assertEqual(51,full['total_count'])
        self.assertEqual(capped,graph.cycle_search(set(reversed(sorted(edges)))))

    def test_long_cycle_and_bounded_work(self):
        edges={(str(i).zfill(2),str((i+1)%13).zfill(2)) for i in range(13)}
        short=graph.cycle_search(edges)
        self.assertEqual([],short['cycles'])
        self.assertFalse(short['complete'])
        self.assertIn('path-length',str(short['reasons']))
        long=graph.cycle_search(edges,max_length=13)
        self.assertEqual(1,long['total_count'])
        self.assertEqual(1,graph.cycle_search({('a','a')})['total_count'])
        tiny=graph.cycle_search(edges,work_limit=1)
        self.assertFalse(tiny['complete'])
        self.assertEqual(1,tiny['work_used'])
        self.assertIn('work budget',str(tiny['reasons']))
        for kwargs in ({'max_cycles':0},{'max_length':-1},{'work_limit':True}):
            with self.assertRaises(ValueError): graph.cycle_search(edges,**kwargs)

    def test_semantics_resolution_and_classification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            files={
              'src/systems/a/index.ts': '''// import { nope } from './missing';
const text = "import X from './fake'";
import type { B } from '../b/types';
import { type B as Other } from '../b/types';
export type { B } from '../b/types';
export { live } from '../b/client';
import '../b/side';
const dynamic = import('../b/client');
const computed = import(anything);
import './missing-real';
''',
              'src/systems/b/types.ts': "import type { A } from '../a';\nexport type B = number;",
              'src/systems/b/client.ts': "import { a } from '../a'; export const live = 1;",
              'src/systems/b/side.ts': 'export const value = 1;',
              'scripts/runner.py':'import os\nfrom typing import TYPE_CHECKING\nif TYPE_CHECKING:\n import util\n',
              'scripts/util.py':'VALUE=1\n',
              'infra/build.ts':'export const build = 1;',
              'broken.py':'def invalid('}
            for rel,text in files.items():
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            index=graph.generate(root,root/'graphs',render=False,config={'module_groups':{'infra-build':['infra/**']}})
            a=[e for e in index['edge_details'] if e['src'].endswith('a/index.ts')]
            self.assertEqual({'type-only','type-re-export','re-export','runtime'},{e['kind'] for e in a})
            unresolved={e['specifier'] for e in index['unresolved_imports']}
            self.assertIn('./missing-real',unresolved)
            self.assertNotIn('./missing',unresolved)
            self.assertNotIn('./fake',unresolved)
            self.assertFalse(index['coverage']['complete'])
            self.assertEqual(2,len(index['parse_errors']))
            self.assertIn('infra-build',index['systems'])
            self.assertIn('outside:scripts',index['systems'])
            self.assertNotIn('_root',index['systems'])
            self.assertTrue(index['runtime_cycles'])
            self.assertTrue(index['type_only_cycles'])
            py=[e for e in index['edge_details'] if e['src']=='scripts/runner.py']
            self.assertEqual(['type-only'],[e['kind'] for e in py])
            with self.assertRaises(ValueError):
                graph.generate(root,root/'graphs',render=False,config={'module_groups':{'one':['infra/**'],'two':['infra/**']}})

    def test_reviewer_regressions_python_root_and_named_type_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'pkg').mkdir()
            (root/'__init__.py').write_text('')
            (root/'pkg/__init__.py').write_text('worker=42')
            (root/'pkg/relative.py').write_text('from . import worker')
            (root/'pkg/worker.py').write_text('import app')
            (root/'app.py').write_text('from pkg import worker')
            (root/'a.ts').write_text("import { type as value } from './b'; import type from './b'; import type, { a } from './b';")
            (root/'b.ts').write_text("import { a } from './a'; export const type=1;")
            index=graph.generate(root,root/'graphs',render=False)
            self.assertIn(['app.py','pkg/worker.py'],index['cycles'])
            relative=[e for e in index['edge_details'] if e['src']=='pkg/relative.py' and e['dst']=='pkg/worker.py']
            self.assertEqual('candidate',relative[0]['resolution_status'])
            self.assertIn(['a.ts','b.ts'],index['runtime_cycles'])
            self.assertEqual(['runtime']*3,[e['kind'] for e in index['edge_details'] if e['src']=='a.ts'])
            for config in ([],False,0,''):
                with self.assertRaises(ValueError):graph.generate(root,root/'graphs',render=False,config=config)

    def test_extension_resolution_stable_across_hash_seeds(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'a.ts').write_text("import './b.js';")
            (root/'b.ts').write_text('export const b=1;')
            (root/'b.jsx').write_text('export const b=2;')
            for seed in ('0','1','7'):
                result=subprocess.run([sys.executable,graph.__file__,str(root),'--out',str(root/'graphs'),'--no-render'],env={**os.environ,'PYTHONHASHSEED':seed},text=True,capture_output=True)
                self.assertEqual(0,result.returncode,result.stderr)
                index=json.loads((root/'graphs/architecture-index.json').read_text())
                self.assertEqual([['a.ts','b.ts']],index['edges'])

    def test_cli_limits_and_score_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for i in range(14):
                (root/f'm{i:02}.ts').write_text(f"import './m{(i+1)%14:02}';")
            cmd=[sys.executable,str(Path(graph.__file__)),str(root),'--out',str(root/'graphs'),'--no-render','--max-cycles','3','--max-cycle-length','14','--cycle-work-limit','5000']
            proc=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(0,proc.returncode,proc.stderr)
            self.assertIn('cycle samples:',proc.stdout)
            index=json.loads((root/'graphs/architecture-index.json').read_text())
            self.assertEqual(1,index['cycle_analysis']['total_count'])
            risk=scorecard.score(index,{})
            self.assertNotIn('cycles',risk)
            self.assertEqual(1,risk['cycle_samples'])
            self.assertEqual(risk['risk_points'],sum(v['points'] for v in risk['score_model']['contributions'].values()))
            self.assertIn('not verified defects',scorecard.markdown(risk))
            bad=subprocess.run(cmd+['--max-cycles','0'],text=True,capture_output=True)
            self.assertEqual(2,bad.returncode)

if __name__=='__main__': unittest.main()

from __future__ import annotations
import unittest
from scripts import architecture_boundary_check as boundary

class BoundaryPolicyTests(unittest.TestCase):
    def index(self):
        return {'systems':{'a':['src/a/index.ts'],'b':['src/b/client.ts']},'edges':[['src/a/index.ts','src/b/client.ts']],
                'edge_details':[{'src':'src/a/index.ts','dst':'src/b/client.ts','kind':'runtime'}],
                'coverage':{'complete':False,'limitations':['lexical coverage only']}}

    def test_unconfigured_convention_candidate_not_violation(self):
        result=boundary.report(self.index(),{})
        self.assertEqual([],result['violations'])
        self.assertEqual(1,result['candidate_count'])
        self.assertTrue(result['findings']['incomplete_analysis'])

    def test_specialized_exports_reject_old_heuristic(self):
        result=boundary.report(self.index(),{'module_exports':{'b':{'entrypoints':['src/b/client.ts']}}})
        self.assertEqual([],result['violations'])
        self.assertEqual(1,len(result['findings']['false_positives']))
        result=boundary.report(self.index(),{'module_exports':{'b':[]}})
        self.assertEqual(1,result['count'])
        self.assertEqual('confirmed_policy_violation',result['violations'][0]['disposition'])
        self.assertEqual(1,boundary.report(self.index(),{'public_entrypoints':{'b':[]}})['count'])

    def test_explicit_rule_and_semantic_filter(self):
        config={'forbidden_imports':[{'from':'src/a/**','to':'src/b/**'}]}
        self.assertEqual(1,boundary.report(self.index(),config)['count'])
        config['dependency_kinds']=['type-only']
        self.assertEqual(0,boundary.report(self.index(),config)['count'])
        index=self.index();index['edges'].append(['src/b/client.ts','src/a/index.ts'])
        index['edge_details'].append({'src':'src/b/client.ts','dst':'src/a/index.ts','kind':'type-only'})
        result=boundary.report(index,{'acyclic':True})
        cycle=[v for v in result['violations'] if v['type']=='cycle'][0]
        self.assertEqual(['runtime','type-only'],cycle['dependency_kinds'])
        result=boundary.report(index,{'acyclic':True,'dependency_kinds':['runtime']})
        self.assertFalse(any(v['type']=='cycle' for v in result['violations']))

    def test_candidate_python_binding_does_not_confirm_policy(self):
        index=self.index()
        index['edge_details'][0]['resolution_status']='candidate'
        index['edges'].append(['src/b/client.ts','src/a/index.ts'])
        index['edge_details'].append({'src':'src/b/client.ts','dst':'src/a/index.ts','kind':'runtime'})
        config={'acyclic':True,'module_exports':{'b':[]},'forbidden_imports':[{'from':'src/a/**','to':'src/b/**'}]}
        result=boundary.report(index,config)
        self.assertEqual([],result['violations'])
        self.assertTrue(any(v.get('binding_uncertain') for v in result['findings']['investigation_candidates']))

    def test_cycle_kind_labels_respect_policy_filter(self):
        index={'edge_details':[{'src':'a','dst':'b','kind':'runtime'},{'src':'a','dst':'b','kind':'type-only'},{'src':'b','dst':'a','kind':'runtime'}]}
        result=boundary.report(index,{'acyclic':True,'dependency_kinds':['runtime']})
        cycle=next(item for item in result['violations'] if item['type']=='cycle')
        self.assertEqual(['runtime'],cycle['dependency_kinds'])

    def test_missing_input_never_complete(self):
        result=boundary.report({}, {})
        self.assertTrue(result['findings']['incomplete_analysis'])
        for cfg in ({'module_exports':{'a':'*'}},{'dependency_kinds':['garbage']},{'dependency_kinds':[{}]},{'acyclic':'true'},{'module_exports':{'b':{'entrypoint':['src/b.ts']}}},{'forbidden_imports':'src/*'},{'forbidden_imports':[{'from':None,'to':'x'}]}):
            with self.assertRaises(ValueError):boundary.report({},cfg)

if __name__=='__main__': unittest.main()

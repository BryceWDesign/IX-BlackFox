import json
import random
import tempfile
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path
from ix_zero.representation_growth import RepresentationMemory
from ix_zero.representation_growth_experiment import transfer
from ix_zero.research_workspace import ResearchWorkspace


def packet(seed=87):
    pts=list(product(range(-4,6),repeat=2));random.Random(seed).shuffle(pts)
    rows=[[list(x),[x[0]*x[1] if x[0]<x[1] else sum(x)]] for x in pts]
    return {'train':rows[:24],'pool':rows[24:48],'audit_sources':{'a':rows[48:60],'b':deepcopy(rows[48:60])},'provenance':{'a':['A'],'b':['B']},'query_budget':3}


class RepresentationGrowthTests(unittest.TestCase):
    def test_inferred_conditional_executable(self):
        m=RepresentationMemory();r=m.learn('first',**packet());self.assertTrue(r['promoted'])
        self.assertEqual(r['candidate']['tree'][0],'if');self.assertEqual(m.predict('first',[-9,11]),(-99,));self.assertEqual(m.predict('first',[11,-9]),(2,))
        self.assertIsNone(m.predict('first',['a',1]));self.assertFalse(r['actual_independence_verified'])

    def test_reusable_grammar_and_dependency_withdrawal(self):
        a,b=transfer(87);self.assertEqual(a['correct'],64);self.assertEqual(b['abstained'],64)
        self.assertEqual(a['report']['candidate']['dependencies'],['source'])
        self.assertEqual(a['contradiction_control']['withdrawn'],['source','target']);self.assertIsNone(a['after_withdrawal'])
        self.assertEqual(a['report']['search']['total_expression_attempts'],b['report']['search']['total_expression_attempts'])

    def test_audit_not_training_and_no_replacement(self):
        a=packet();b=deepcopy(a);b['audit_sources']['a'][0][1][0]+=11
        r=RepresentationMemory().learn('k',**a);s=RepresentationMemory().learn('k',**b)
        self.assertEqual(r['candidate'],s['candidate']);self.assertEqual(r['queries'],s['queries']);self.assertFalse(s['promoted']);self.assertEqual(s['reason'],'audit_contradiction')

    def test_pool_unqueried_labels_not_used(self):
        a=packet();r=RepresentationMemory().learn('k',**a);queried={tuple(q['input']) for q in r['queries']}
        b=deepcopy(a)
        for x,y in b['pool']:
            if tuple(x) not in queried:y[0]+=100
        s=RepresentationMemory().learn('k',**b);self.assertEqual(r['candidate'],s['candidate']);self.assertEqual(r['queries'],s['queries'])

    def test_provenance_and_partitions(self):
        a=packet();a['provenance']['b']=['A'];r=RepresentationMemory().learn('k',**a);self.assertFalse(r['promoted']);self.assertFalse(r['audits'])
        a=packet();a['pool'].append(a['train'][0]);self.assertRaises(ValueError,RepresentationMemory().learn,'k',**a)
        a=packet();self.assertRaises(ValueError,RepresentationMemory().learn,'k',**a,budget=50001)
        self.assertRaises(ValueError,RepresentationMemory().learn,'k',**a,max_nodes=11)

    def test_workspace_dispatch_checkpoint_and_contradiction(self):
        w=ResearchWorkspace();r=w.execute({'command':'task','key':'first',**packet()});self.assertEqual(r['chosen'],'representation_inquire');self.assertTrue(r['result']['promoted'])
        self.assertEqual(w.execute({'command':'representation_predict','key':'first','input':[11,-9]})['value'],(2,))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json';w.save(p);m=ResearchWorkspace.load(p)
            self.assertEqual(m.execute({'command':'representation_inventory'}),w.execute({'command':'representation_inventory'}))
            self.assertEqual(m.execute({'command':'representation_challenge','key':'first','input':[11,-9],'observed':[3]})['withdrawn'],['first'])
            mirror=m.execute({'command':'architecture_mirror'});self.assertIn('representation_growth',mirror['modules']);self.assertEqual(mirror['runtime']['invented_representations'],0)
            m.save(p);n=ResearchWorkspace.load(p);self.assertIsNone(n.execute({'command':'representation_predict','key':'first','input':[11,-9]})['value'])
            o=json.loads(p.read_text());o['payload']['events'].pop();p.write_text(json.dumps(o));self.assertRaises(ValueError,ResearchWorkspace.load,p)

    def test_return_is_not_mutable_state(self):
        m=RepresentationMemory();r=m.learn('first',**packet());r['candidate']['tree']=('leaf',(('const',42),));self.assertEqual(m.predict('first',[11,-9]),(2,))

    def test_extended_budget_is_counted(self):
        a=packet();a['query_budget']=0;r=RepresentationMemory().learn('k',**a,budget=1000,max_nodes=9)
        self.assertLessEqual(r['search']['total_expression_attempts'],1000);self.assertLessEqual(r['search']['total_predicate_attempts'],1000)
        self.assertEqual(r['search']['max_nodes'],9)

if __name__=='__main__':unittest.main()

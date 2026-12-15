import json
import tempfile
import unittest
from copy import deepcopy
from itertools import product
from pathlib import Path
from ix_zero.structural import StructuralMemory, data, evaluate, translate_flat
from ix_zero.representation_growth import RepresentationMemory, execute
from ix_zero.research_workspace import ResearchWorkspace


def packet(train,audit,pool=()):
    return {'train':train,'pool':list(pool),'audit_sources':{'a':audit,'b':deepcopy(audit)},'provenance':{'a':['A'],'b':['B']},'stages':1,'query_budget':0}


def squares_packet():
    return packet([([2,3],[4,9]),([1,4,5],[1,16,25]),([6],[36])],[([7,8],[49,64]),([0,9],[0,81]),([],[])])


def nested_packet():
    return packet([([[2,3],[4]],[[4,9],[16]]),([[1,5],[6,2]],[[1,25],[36,4]]),([[7],[3,8],[0]],[[49],[9,64],[0]])],[([[9,10],[11]],[[81,100],[121]]),([[],[12]],[[],[144]]),([],[])])


def flat_packet():
    pts=list(product(range(-3,5),repeat=2))
    import random
    random.Random(231).shuffle(pts)
    rows=[(x,(sum(x),x[0]*x[1])) for x in pts]
    return {'train':rows[:20],'pool':rows[20:28],'audit_sources':{'a':rows[28:36],'b':rows[28:36]},'provenance':{'a':['A'],'b':['B']},'query_budget':0}


def bridge_packet():
    tr=[[[1,4],[2,3]],[[5,7]],[[0,6],[-1,3],[3,3]]];au=[[[7,8],[9,2]],[],[[-2,4]]]
    f=lambda x:[[a+b,a*b] for a,b in x]
    return packet([(x,f(x)) for x in tr],[(x,f(x)) for x in au])


class StructuralTests(unittest.TestCase):
    def test_variable_length_map_and_empty(self):
        m=StructuralMemory();r=m.learn('square',**squares_packet(),decomposition_depth=0)
        self.assertTrue(r['promoted']);self.assertEqual(m.predict('square',[10,11,12]),(100,121,144));self.assertEqual(m.predict('square',[]),())
        self.assertFalse(r['actual_independence_verified']);self.assertIsNone(m.predict('square',['opaque']))

    def test_recursive_decomposition_is_not_fixed_flat_search(self):
        m=StructuralMemory();r=m.learn('nested',**nested_packet(),reuse=False,decomposition_depth=2)
        self.assertTrue(r['promoted']);self.assertEqual(m.predict('nested',[[10,11],[],[12,13,14]]),((100,121),(),(144,169,196)))
        self.assertLessEqual(r['total_attempts'],6000);self.assertTrue(any(a['status']=='lifted' for a in r['search_rounds'][0]['decomposition']))
        control=StructuralMemory().learn('nested',**nested_packet(),reuse=False,decomposition_depth=0);self.assertFalse(control['promoted'])

    def test_reuse_and_transitive_withdrawal(self):
        m=StructuralMemory();self.assertTrue(m.learn('square',**squares_packet(),decomposition_depth=0)['promoted'])
        r=m.learn('nested',**nested_packet(),decomposition_depth=0);self.assertTrue(r['promoted']);self.assertEqual(r['candidate']['dependencies'],['square'])
        tr=[([[[2,3]],[[4]]],[[[4,9]],[[16]]]),([[[1,5],[6,2]]],[[[1,25],[36,4]]]),([[[7]],[[3,8],[0]]],[[[49]],[[9,64],[0]]])]
        au=[([[[9,10],[11]]],[[[81,100],[121]]]),([[],[[12]]],[[],[[144]]]),([],[])]
        r=m.learn('third',**packet(tr,au),decomposition_depth=0);self.assertTrue(r['promoted']);self.assertEqual(r['candidate']['dependencies'],['nested'])
        r=m.challenge('square',[2,3],[0,0]);self.assertEqual(r['withdrawn'],['square','nested','third']);self.assertIsNone(m.predict('third',[[[10]]]))

    def test_alternate_alignment(self):
        p=packet([([2,3,4],[16,9,4]),([1,4,5],[25,16,1]),([6,2],[4,36])],[([7,8],[64,49]),([0,9],[81,0]),([],[])])
        m=StructuralMemory();r=m.learn('reverse',**p);self.assertTrue(r['promoted']);a=r['search_rounds'][0]['decomposition'];self.assertEqual(a[0]['status'],'inconsistent_element_relation');self.assertEqual(a[1]['status'],'lifted');self.assertEqual(m.predict('reverse',[11,12,13]),(169,144,121))

    def test_audit_scope_and_labels_do_not_select_program(self):
        p=squares_packet();q=deepcopy(p);q['audit_sources']['a']=[([101],[7]),([102],[8]),([103],[9])];q['audit_sources']['b']=deepcopy(q['audit_sources']['a'])
        a=StructuralMemory().learn('s',**p,decomposition_depth=0);b=StructuralMemory().learn('s',**q,decomposition_depth=0)
        self.assertEqual(a['candidate'],b['candidate']);self.assertEqual(a['search_rounds'],b['search_rounds']);self.assertFalse(b['promoted']);self.assertEqual(b['reason'],'audit_contradiction')

    def test_unqueried_pool_label_isolation(self):
        p=squares_packet();p['pool']=[([10],[100]),([11],[121]),([12],[144])];p['query_budget']=1
        a=StructuralMemory().learn('s',**p,decomposition_depth=0);q=deepcopy(p);queried={r['input'] for r in a['queries']}
        q['pool']=[(x,y if tuple(x) in queried else [777]) for x,y in q['pool']]
        b=StructuralMemory().learn('s',**q,decomposition_depth=0);self.assertEqual(a['candidate'],b['candidate']);self.assertEqual(a['queries'],b['queries'])

    def test_provenance_and_disjoint_scope(self):
        p=squares_packet();p['provenance']['b']=['A'];r=StructuralMemory().learn('s',**p);self.assertFalse(r['promoted']);self.assertEqual(r['reason'],'provenance_insufficient');self.assertEqual(r['audits'],[])
        p=squares_packet();p['pool']=[p['train'][0]];self.assertRaises(ValueError,StructuralMemory().learn,'s',**p)
        self.assertRaises(ValueError,StructuralMemory().learn,'flat:x',**squares_packet())

    def test_structured_type_and_resource_bounds(self):
        self.assertRaises(ValueError,data,[0]*65);self.assertRaises(ValueError,data,{'not':'a supported tree'});self.assertRaises(ValueError,data,True)
        v=1
        for _ in range(10):v=[v]
        self.assertRaises(ValueError,data,v);self.assertIsNone(evaluate(('map',('arg',),('item',)),[1,2,3],{},fuel=2))
        self.assertRaises(ValueError,StructuralMemory().learn,'s',**squares_packet(),budget=30001)
        r=StructuralMemory().learn('s',**squares_packet(),budget=256);self.assertLessEqual(r['total_attempts'],256)

    def test_symbolic_grouping_and_new_symbols(self):
        tr=[([['a',1],['b',2],['a',3]],[[['a',1],['a',3]],[['b',2]]]),([['c',7],['c',9]],[[['c',7],['c',9]]]),([['b',1],['a',1]],[[['b',1]],[['a',1]]])]
        au=[([['d',1],['e',2],['d',3]],[[['d',1],['d',3]],[['e',2]]]),([],[]),([['z',1]],[[['z',1]]])]
        m=StructuralMemory();r=m.learn('group',**packet(tr,au));self.assertTrue(r['promoted']);self.assertEqual(m.predict('group',[['unseen',8],['other',4],['unseen',5]]),((('unseen',8),('unseen',5)),(('other',4),)))

    def test_flat_translation_matches_original_model(self):
        f=RepresentationMemory();r=f.learn('math',**flat_packet());self.assertTrue(r['promoted']);m=translate_flat(f.models['math'])
        for x in product(range(-5,6),repeat=2):self.assertEqual(evaluate(m['term'],x,{}),execute(f.models['math'],x,f.models))
        self.assertIsNone(evaluate(m['term'],['x',1],{}))

    def test_workspace_cross_memory_bridge_and_checkpoint(self):
        w=ResearchWorkspace();self.assertTrue(w.execute({'command':'representation_inquire','key':'math',**flat_packet()})['promoted'])
        r=w.execute({'command':'task','key':'nested',**bridge_packet(),'decomposition_depth':0});self.assertEqual(r['chosen'],'structural_inquire');self.assertTrue(r['result']['promoted']);self.assertEqual(r['result']['candidate']['dependencies'],['flat:math'])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'checkpoint.json';w.save(p);m=ResearchWorkspace.load(p)
            self.assertEqual(m.execute({'command':'structural_inventory'}),w.execute({'command':'structural_inventory'}))
            self.assertEqual(m.execute({'command':'structural_predict','key':'nested','input':[[10,12]]})['value'],((22,120),))
            r=m.execute({'command':'representation_challenge','key':'math','input':[10,12],'observed':[0,0]});self.assertEqual(r['structural_withdrawn'],['nested'])
            self.assertIsNone(m.execute({'command':'structural_predict','key':'nested','input':[[10,12]]})['value'])
            self.assertEqual(m.execute({'command':'architecture_mirror'})['runtime']['structural_productions'],0)
            m.save(p);n=ResearchWorkspace.load(p);self.assertIsNone(n.structures.predict('nested',[[1,2]]))
            o=json.loads(p.read_text());o['payload']['events'].pop();p.write_text(json.dumps(o));self.assertRaises(ValueError,ResearchWorkspace.load,p)

    def test_failed_search_is_visible_to_mirror(self):
        w=ResearchWorkspace();r=w.execute({'command':'structural_inquire','key':'gap',**nested_packet(),'reuse':False,'decomposition_depth':0})
        self.assertFalse(r['promoted']);mirror=w.execute({'command':'architecture_mirror'});self.assertIn('structural',mirror['modules']);self.assertTrue(any(q['skill']=='gap' for q in mirror['research_requests']))

    def test_report_is_not_mutable_state(self):
        m=StructuralMemory();r=m.learn('square',**squares_packet());r['candidate']['term']=('const',0);self.assertEqual(m.predict('square',[9]),(81,))


if __name__=='__main__':unittest.main()

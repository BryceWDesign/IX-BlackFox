import json
import random
import tempfile
import unittest
from itertools import product
from pathlib import Path
from ix_zero.inventive import InventiveMemory, inquire
from ix_zero.research_workspace import ResearchWorkspace
from ix_zero.unified import UnifiedMind
from ix_zero.superiority_experiment import row


def packets(rows):
    return dict(train=rows[:8],pool=rows[8:25],audit_sources={'a':rows[25:],'b':rows[25:]},provenance={'a':['declared-A'],'b':['declared-B']})


def numeric_rows(seed=55):
    pts=list(product(range(-4,6),repeat=2));random.Random(seed).shuffle(pts)
    return [[list(x),x[0]*x[1]+x[0]] for x in pts[:35]]


def grounded_rows(rows):
    return [[[{'a':{'n':x},'b':{'n':y}},['a','blip','b']],{'a':{'n':z},'b':{'n':y}}] for (x,y),z in rows]


class InventiveTests(unittest.TestCase):
    def test_composite_program_and_shift(self):
        m=InventiveMemory();r=m.learn('a',**packets(numeric_rows()))
        self.assertTrue(r['promoted']);self.assertEqual(r['model']['sizes'],[5]);self.assertEqual(m.predict('a',[8,6]),56)
        self.assertFalse(r['provenance']['actual_independence_verified'])

    def test_cross_representation_reuse_and_revocation(self):
        m=InventiveMemory();self.assertTrue(m.learn('base',**packets(numeric_rows()))['promoted'])
        args=packets(grounded_rows(numeric_rows(18)))
        r=m.learn('derived',**args,domain='grounded',budget=120,max_size=3)
        self.assertTrue(r['promoted']);self.assertEqual(r['model']['dependencies'],['base'])
        raw=[{'left':{'n':8},'right':{'n':6}},['left','blip','right']]
        self.assertEqual(m.predict('derived',raw),{'left':{'n':56},'right':{'n':6}})
        r=m.plan({'a':{'n':2},'b':{'n':3}},{'a':{'n':8}});self.assertEqual(len(r['path']),1)
        r=m.challenge('base',[2,3],0);self.assertEqual(r['withdrawn'],['base','derived']);self.assertIsNone(m.predict('derived',raw))
        self.assertEqual(m.plan({'a':{'n':2},'b':{'n':3}},{'a':{'n':8}})['status'],'no_supported_path')

    def test_reuse_ablation(self):
        r=inquire(**packets(grounded_rows(numeric_rows())),domain='grounded',budget=120,max_size=3)
        self.assertFalse(r['promoted']);self.assertIsNone(r['model'])

    def test_single_observer_and_shared_roots_are_provisional(self):
        a=packets(numeric_rows());a['audit_sources'].pop('b');a['provenance'].pop('b')
        r=inquire(**a);self.assertEqual(r['reason'],'provenance_insufficient');self.assertIsNotNone(r['candidate']);self.assertFalse(r['promoted'])
        a=packets(numeric_rows());a['provenance']['b']=['declared-A'];r=inquire(**a);self.assertEqual(r['reason'],'provenance_insufficient')

    def test_corrupt_audit_does_not_select_replacement(self):
        a=packets(numeric_rows());a['audit_sources']['b']=[[*x] for x in a['audit_sources']['b']];a['audit_sources']['b'][0][1]+=1
        r=inquire(**a);self.assertEqual(r['reason'],'audit_contradiction');self.assertFalse(r['promoted']);self.assertEqual(len(r['audits']),10)

    def test_fresh_probe_when_pool_empty(self):
        train=[[[0],0],[[1],1]];audit=[[[2],2],[[3],3],[[4],4]]
        r=inquire(train,[],{'a':audit,'b':audit},provenance={'a':['A'],'b':['B']},max_size=3)
        self.assertFalse(r['promoted']);self.assertEqual(r['reason'],'unresolved_ambiguity');self.assertFalse(r['audits'])
        if r['request']['proposed_input'] is not None:self.assertNotIn(r['request']['proposed_input'],[x for x,_ in train+audit])

    def test_partition_overlap_and_injected_macro_rejected(self):
        a=packets(numeric_rows());a['pool'].append(a['train'][0]);self.assertRaises(ValueError,inquire,**a)
        a=packets(numeric_rows());self.assertRaises(ValueError,InventiveMemory().learn,'x',**a,_macros=())

    def test_checkpoint_replay_and_mirror(self):
        w=ResearchWorkspace();r=w.execute({'command':'invent_inquire','key':'one',**packets(numeric_rows())});self.assertTrue(r['promoted'])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'state.json';w.save(p);n=ResearchWorkspace.load(p);self.assertEqual(n.execute({'command':'invent_predict','key':'one','input':[8,6]})['value'],56)
            o=json.loads(p.read_text());o['payload']['events'].pop();p.write_text(json.dumps(o));self.assertRaises(ValueError,ResearchWorkspace.load,p)
        mirror=w.execute({'command':'architecture_mirror'});self.assertIn('inventive',mirror['modules']);self.assertFalse(mirror['semantic_self_comprehension'])

    def test_external_return_mutation_does_not_mutate_memory(self):
        m=InventiveMemory();r=m.learn('a',**packets(numeric_rows()));r['model']['expressions'][:]=[('const',0)]
        self.assertEqual(m.predict('a',[8,6]),56)

    def test_coupled_native_query(self):
        m=UnifiedMind();m.apply('coupled_start',('prep','x'),2,5)
        pts=list(product(('raw','ready'),product(range(5),repeat=2)));random.Random(0).shuffle(pts)
        for i,(tag,v) in enumerate(pts[:8]):m.apply('coupled_observe',*row(2,'gate',5,'fit',i,tag,v))
        cs=[row(2,'gate',5,'pool',i,t,v)[:3] for i,(t,v) in enumerate(pts[8:])]
        q=m.coupled_query(cs);self.assertIsNotNone(q);self.assertGreater(q['disagreement'],0);self.assertEqual(q['kind'],'observe')
        self.assertEqual(m.advance(m.joint([], [0,0]),[('prep','x')],cs)['action'],'inquire')

class PortfolioTests(unittest.TestCase):
    def test_fold_selection(self):
        from ix_zero.grid_portfolio import solve
        train=[([[1,2,3],[4,5,6]],[[3,2,1],[6,5,4]]),([[2,3],[4,5]],[[3,2],[5,4]]),([[7,8,9]],[[9,8,7]])]
        r=solve(train,[[[4,3,2],[9,8,7]]],budget=1000)
        self.assertEqual(r['predictions'][0],((2,3,4),(7,8,9)))
        self.assertGreater(max(r['fold_scores'].values()),0)

class StrictLegacyAuditTests(unittest.TestCase):
    def test_declared_independence_required_for_existing_explore(self):
        w=ResearchWorkspace();audit=[[x,x+1] for x in (5,6,7)]
        request={'command':'explore','train':[[1,2],[2,3]],'pool':[[3,4],[4,5]],'audit_sources':{k:audit for k in ('a','b','c')},'depth':1,'budget':8,'query_budget':1,'provenance':{'a':['root'],'b':['root'],'c':['different']}}
        r=w.execute(request);self.assertFalse(r['promoted']);self.assertTrue(r['audit_conflicts']);self.assertFalse(r['audit_source_votes'][0]['declared_disjoint'])
        request['provenance']={k:[k] for k in ('a','b','c')};r=w.execute(request);self.assertTrue(r['promoted']);self.assertFalse(r['audit_source_votes'][0]['actual_independence_verified'])

    def test_gcd_representation_switch(self):
        from math import gcd
        pts=list(product(range(2,18),repeat=2));random.Random(42).shuffle(pts);rows=[[list(x),gcd(*x)] for x in pts[:70]]
        m=InventiveMemory();r=m.learn('g',train=rows[:12],pool=rows[12:40],audit_sources={'a':rows[40:],'b':rows[40:]},provenance={'a':['A'],'b':['B']},budget=12000)
        self.assertTrue(r['promoted']);self.assertTrue(r['search']['representation_switch']);self.assertEqual(m.predict('g',[42,30]),6)
        self.assertLessEqual(r['search']['total_attempts'],12000)

class ScopeRevisionTests(unittest.TestCase):
    def test_boundary_request_and_fresh_revision(self):
        from math import gcd
        pts=list(product(range(2,18),repeat=2));random.Random(42).shuffle(pts);rows=[[list(x),gcd(*x)] for x in pts[:70]]
        def pack(rows):return dict(train=rows[:12],pool=rows[12:40],audit_sources={'a':rows[40:],'b':rows[40:]},provenance={'a':['A'],'b':['B']})
        m=InventiveMemory();r=m.learn('base',**pack(rows),budget=12000);self.assertTrue(r['promoted'])
        self.assertEqual(m.detail('base',[-9,6])['reason'],'unobserved_sign_regime')
        self.assertIsNone(m.challenge('base',[-9,6],3)['consistent']);self.assertEqual(m.predict('base',[42,30]),6)
        self.assertRaises(ValueError,m.revise,'invalid','base',**pack(rows),budget=1200)
        pts=[x for x in product(range(-10,11),repeat=2) if x[0]<=0 or x[1]<=0];random.Random(26).shuffle(pts)
        first=[(0,0),(-8,0),(0,8),(-8,-8),(-8,6),(8,-6),(21,22),(22,23),(8,0),(0,-8)]
        pts=first+[x for x in pts if x not in first];rows=[[list(x),gcd(*x)] for x in pts[:70]]
        r=m.revise('new','base',**pack(rows),budget=1200);self.assertTrue(r['promoted']);self.assertEqual(m.predict('new',[-99,66]),33);self.assertEqual(m.predict('new',[0,90]),90);self.assertEqual(m.predict('new',[42,30]),6)

class CreativeReframeTests(unittest.TestCase):
    def test_minimal_assumption_relaxation_not_hard_exclusion(self):
        from ix_zero.reframe import analyze
        edges=[('a','first','b'),('b','second','z'),('a','hard','z'),('a','normal','c'),('c','first','d'),('d','normal','z')]
        r=analyze('a','z',edges,assumed=['first','second'],forbidden=['hard'])
        self.assertEqual(r['minimum_relaxations'],1);self.assertEqual(r['alternatives'][0]['relax_assumptions'],['first']);self.assertEqual(r['alternatives'][0]['steps'],3)
        self.assertTrue(any(x['steps']==2 and len(x['relax_assumptions'])==2 for x in r['alternatives']))
        self.assertTrue(all(a!='hard' for x in r['alternatives'] for _,a,_ in x['path']))
        self.assertEqual(analyze('a','z',edges,forbidden=['hard','first'])['status'],'unreachable_under_hard_constraints')

    def test_novelty_when_models_agree(self):
        m=UnifiedMind();m.apply('coupled_start',('prep','x'),2,5)
        for i,(tag,v) in enumerate([('raw',(0,1)),('raw',(1,2)),('raw',(2,3)),('ready',(0,1)),('ready',(1,2)),('ready',(2,3))]):m.apply('coupled_observe',*row(2,'gate',5,'fit',i,tag,v))
        cs=[row(2,'gate',5,'pool',i,t,v)[:3] for i,(t,v) in enumerate(product(('raw','ready'),product(range(5),repeat=2)))]
        q=m.coupled_query(cs);self.assertEqual(q['strategy'],'novelty');self.assertEqual(q['disagreement'],0)
        self.assertNotIn((q['vector']),[(0,1),(1,2),(2,3)])

    def test_frozen_selection_before_contents_and_worker(self):
        from tools.frozen_arc import selection,evaluate
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);task={'train':[{'input':[[1,2,3]],'output':[[3,2,1]]},{'input':[[4,5]],'output':[[5,4]]}],'test':[{'input':[[6,7,8]],'output':[[8,7,6]]}]}
            for name in ('testa','testb','007bbfb7'):(p/(name+'.json')).write_text('unparsed')
            sel=selection(p,2,71,1000);self.assertEqual(set(sel['ids']),{'testa','testb'})
            for name in ('testa','testb'):(p/(name+'.json')).write_text(json.dumps(task))
            r=evaluate(p,sel);self.assertEqual(len(r['rows']),6);self.assertEqual(r['summary']['enumerator']['abstentions'],2);self.assertEqual(r['summary']['objects']['exact_tasks'],2);self.assertEqual(r['summary']['relational']['exact_tasks'],2);self.assertTrue(all(v['errors']==0 for v in r['summary'].values()))
            sel['source_hashes']={};self.assertRaises(ValueError,evaluate,p,sel)


if __name__=='__main__':unittest.main()

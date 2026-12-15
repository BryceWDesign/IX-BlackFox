import unittest
from itertools import product
from copy import deepcopy
from ix_zero.lifecycle_v10 import Lifecycle,Grant
from ix_zero.lifecycle_v10_experiment import anchor,slot_grants,balloons
from ix_zero.reciprocal_v10 import truth
from ix_zero.reciprocal_v10_experiment import Host,dataset
from ix_zero.lifecycle_v10_experiment import host_grants
from ix_zero.capability_v10 import digest

class LifecycleTests(unittest.TestCase):
    def make(self):
        s=Lifecycle();anchor(s,9);return s
    def pair(self,s):
        r=s.acquire_round({'pair':(2,[g for g,y in slot_grants('pair',9,'src')],[g for g,y in slot_grants('pair',19,'val')])})
        self.assertIsNotNone(r['pair']['tool']);return r
    def test_anchor(self):
        s=self.make();self.assertEqual(8,len(truth(s.state()['aliases']['anchor'],s.state()['bank'])))
        self.assertEqual(1,len(s.state()['bank']))
    def test_pair_uses_anchor(self):
        s=self.make();r=self.pair(s);self.assertTrue(all(f[0]=='call' for f in r['pair']['program']['features']))
    def test_target_reference_denied(self):
        s=self.make();called=[]
        with self.assertRaises(ValueError):s.predict('anchor',Grant('e',1,lambda i,j:0,lambda:called.append(1)))
        self.assertFalse(called)
    def test_episode_reuse(self):
        s=self.make();g=Grant('e',1,lambda i,j:0)
        s.predict('anchor',g)
        with self.assertRaises(ValueError):s.predict('anchor',g)
    def test_dynamic_scope(self):
        s=self.make();called=[];r=s.predict('anchor',Grant('e',1,lambda i,j:called.append(1),static=False))
        self.assertEqual(r['status'],'unsupported_dynamic_scope');self.assertFalse(called)
    def test_denial(self):
        s=self.make();r=s.predict('anchor',Grant('e',1,lambda i,j:None));self.assertIsNone(r['value']);self.assertEqual(1,len(r['trace']['receipts']))
    def test_snapshot_detached(self):
        s=self.make();r=s.state();r['bank'].clear();r['events'].clear();self.assertEqual(1,len(s.state()['bank']))
    def test_event_chain(self):
        s=self.make();self.pair(s);previous='0'*64
        for e in s.state()['events']:
            self.assertEqual(previous,e['previous']);self.assertEqual(e['digest'],digest({k:v for k,v in e.items() if k!='digest'}));previous=e['digest']
    def test_monitor_quarantine(self):
        s=self.make();self.pair(s);s.monitor('anchor',Grant('mon',1,lambda i,j:0,lambda:1))
        self.assertEqual(2,len(s.state()['blocked']));calls=[];r=s.predict('pair',Grant('p',2,lambda i,j:calls.append(1)))
        self.assertIsNone(r['value']);self.assertFalse(calls)
    def test_repair(self):
        s=self.make();self.pair(s);st=s.state();h=Host(truth(st['aliases']['anchor'],st['bank']),'swapped',9);d=dataset(h,9,'repair')
        grants={'pair':[g for g,y in host_grants(h,2,'validation',reference=True)]}
        r=s.repair_instrument('anchor','pair',d['sparse'],d['validation'],grants)
        self.assertTrue(r['admitted']);self.assertFalse(s.state()['blocked']);self.assertEqual(st['bank'],s.state()['history'][0]['bank'])
        old=Host(truth(st['aliases']['anchor'],st['bank']),'native',9)
        with self.assertRaises(ValueError):s.predict_retained(0,'pair',Grant('ungranted',2,lambda i,j:0))
        for g,y in host_grants(old,2,'old-target'):self.assertEqual(s.predict_retained(0,'pair',g,prior_context=True)['value'],y)
        for g,y in host_grants(h,2,'target'):self.assertEqual(s.predict('pair',g)['value'],y)
    def test_missing_anchor(self):
        s=self.make();self.pair(s);st=s.state();h=Host(truth(st['aliases']['anchor'],st['bank']),'no_anchor',9);d=dataset(h,9,'repair')
        r=s.repair_instrument('anchor','pair',d['sparse'],d['validation'],{'pair':[g for g,y in host_grants(h,2,'validation',reference=True)]})
        self.assertFalse(r['admitted']);self.assertEqual(2,len(r['search']['viable']));self.assertTrue(s.state()['blocked'])
    def test_reused_repair_evidence(self):
        s=self.make();self.pair(s);st=s.state();h=Host(truth(st['aliases']['anchor'],st['bank']),'swapped',9);d=dataset(h,9,'repair')
        with self.assertRaises(ValueError):s.repair_instrument('anchor','pair',d['sparse'],d['sparse'],{'pair':[]})
        self.assertTrue(s.state()['blocked'])
    def test_unseen_task_withholds(self):
        s=Lifecycle();r=s.predict('x',Grant('e',1,lambda i,j:self.fail('unknown task read')));self.assertIsNone(r['value'])
    def test_grid_observed(self):
        s=Lifecycle();g=((1,2),(3,4));r=s.grid(((g,g),),(g,),prefix_limit=1);self.assertEqual(r['predictions'],[g]);self.assertFalse(r['authorization'])
    def test_balloons(self):
        r=balloons(76001,'cumulative');self.assertEqual(16,sum(r['summary'][k] for k in ('correct','wrong','withheld')))

if __name__=='__main__':unittest.main()

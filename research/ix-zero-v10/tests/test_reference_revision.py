import unittest,tempfile
from pathlib import Path
from ix_zero.adaptive import canonical,Authority,sign_measurements
from ix_zero.reference_learning import ReferenceEpisode
from ix_zero.reference_revision import ReferenceRevision,RevisionExperience
from ix_zero.reference_revision_workspace import ReferenceRevisionWorkspace

A=('arg',);NOTE={'concept':'unknown','expression':('add',A,('const',4)),'explanation':'Unverified definition.'}
CAT=[{'id':'note','concept':'unknown','kind':'brief','bytes':len(canonical(NOTE))}]
KEYS={'a':b'a'*32,'b':b'b'*32};AUTH=Authority({k:(v,[k]) for k,v in KEYS.items()})
LAW=lambda x:x-4

def receipts(scope,law=LAW):return [sign_measurements(k,v,scope,[(x,law(x)) for x in range(20,28)]) for k,v in KEYS.items()]
def initial(key):
    s=ReferenceEpisode(key,'unknown',CAT,list(range(10)));r=s.tick(lambda _:NOTE,lambda _,x:LAW(x),byte_budget=1000,queries=6,work=2000)
    if r['status']!='no_supported_explanation':raise AssertionError(r)
    return s

class RevisionTests(unittest.TestCase):
    def test_repair_and_audit(self):
        s=initial('a');e=ReferenceRevision(s);r=e.search(lambda _,x:LAW(x),work=1000,queries=8);self.assertEqual(r['edit'],('operator','add','sub'));self.assertIsNone(e.predict(30));scope=e.freeze();self.assertTrue(e.audit(AUTH,receipts(scope))['promoted']);self.assertEqual(e.predict(30),26)
        self.assertFalse(e.challenge(31,12)['retained']);self.assertIsNone(e.predict(30))
    def test_failed_audit_no_authority(self):
        e=ReferenceRevision(initial('a'));e.search(lambda _,x:LAW(x),work=1000,queries=8);scope=e.freeze();self.assertFalse(e.audit(AUTH,receipts(scope,lambda x:x+7))['promoted']);self.assertIsNone(e.predict(30));self.assertFalse(set(e.rows)&e.audit_inputs)
    def test_acquired_edit_reduces_work(self):
        mem=RevisionExperience()
        for i in range(6):
            e=ReferenceRevision(initial(str(i)));e.search(lambda _,x:LAW(x),work=1000,queries=8);e.audit(AUTH,receipts(e.freeze()));mem.record(e)
        self.assertEqual(mem.freeze()['edits'],(('operator','add','sub'),))
        a=ReferenceRevision(initial('new'),edits=mem.edits);b=ReferenceRevision(initial('new'))
        for e in (a,b):e.search(lambda _,x:LAW(x),work=1000,queries=8);self.assertTrue(e.audit(AUTH,receipts(e.freeze()))['promoted'])
        self.assertLess(a.work,b.work);self.assertEqual(a.predict(100),96);self.assertEqual(b.predict(100),96)
    def test_grant_exhaustion(self):
        e=ReferenceRevision(initial('a'));r=e.search(lambda _,x:LAW(x),work=1,queries=1);self.assertEqual(r['status'],'no_repair');self.assertLessEqual(e.work,1);self.assertLessEqual(e.queries,1);self.assertIsNone(e.predict(30))
    def test_workspace_journal(self):
        w=ReferenceRevisionWorkspace(lambda kind,x:NOTE if kind=='reference_read' else LAW(x['input']),AUTH)
        w.execute({'command':'reference_register','key':'a','target':'unknown','catalog':CAT,'pool':list(range(10))});w.execute({'command':'reference_tick','key':'a','grant':{'byte_budget':1000,'work':2000,'queries':8}})
        w.execute({'command':'revision_reference_begin','key':'a'});w.execute({'command':'revision_reference_tick','key':'a','work':1000,'queries':8});scope=w.execute({'command':'revision_reference_freeze','key':'a'});self.assertTrue(w.execute({'command':'revision_reference_audit','key':'a','receipts':receipts(scope)})['promoted'])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'checkpoint';head=w.save(p);v=ReferenceRevisionWorkspace.load(p,lambda *_:self.fail('live replay'),AUTH,expected_head=head);self.assertEqual(v.execute({'command':'revision_reference_predict','key':'a','input':100})['prediction'],96)

if __name__=='__main__':unittest.main()

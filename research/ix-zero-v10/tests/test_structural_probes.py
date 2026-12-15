import unittest
from ix_zero.structural import data
from ix_zero.structural_probes import generate, propose
from ix_zero.structural_probes_experiment import trial
from ix_zero.research_workspace import ResearchWorkspace


class StructuralProbeTests(unittest.TestCase):
    def test_probe_generation_is_bounded_and_unique(self):
        inputs=[[1,2,3],[0,4],[5],[2,0,1]]
        a,n=generate(inputs,limit=24,exclude=[[-1,2,3]])
        self.assertEqual(len(a),len(set(a)));self.assertLessEqual(len(a),24);self.assertLessEqual(n,2048)
        self.assertFalse(set(map(data,inputs))&set(a));self.assertNotIn((-1,2,3),a)
        self.assertEqual((a,n),generate(inputs,limit=24,exclude=[[-1,2,3]]))
        self.assertTrue(any(any(type(v) is int and v<0 for v in x) for x in a))
        self.assertRaises(ValueError,generate,inputs,limit=65)

    def test_workspace_proposes_without_oracle_or_state_change(self):
        w=ResearchWorkspace();tr=[([1,2,3],[1,2,3]),([0,4],[0,4]),([5],[5]),([2,0,1],[2,0,1])]
        r=w.execute({'command':'structural_probes','train':tr,'requests':2,'decomposition_depth':0})
        self.assertFalse(r['promoted']);self.assertEqual(w.events,[]);self.assertEqual(w.structures.models,{})
        self.assertTrue(r['requests'][0]['disagreement_gain']>0)
        self.assertTrue(all(not a['observed'] and 'label' not in a for a in r['requests']))
        self.assertEqual(r,propose(tr,{},requests=2,decomposition_depth=0))

    def test_host_measures_one_requested_input(self):
        e=trial(683000,'absolute_value');self.assertEqual(e['arms']['guided']['correct'],24)
        self.assertEqual(e['arms']['no_new_label']['abstained'],24)
        self.assertEqual(len(e['arms']['guided']['measured']),1);self.assertEqual(len(e['arms']['random']['measured']),1)
        self.assertEqual(e['arms']['guided']['measured'][0][0],e['proposal']['requests'][0]['input'])


if __name__=='__main__':unittest.main()

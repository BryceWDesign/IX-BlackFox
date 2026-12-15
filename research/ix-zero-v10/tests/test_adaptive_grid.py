import unittest
from unittest.mock import patch
from ix_zero.adaptive_grid import solve

class AdaptiveGridTests(unittest.TestCase):
    def test_budget_and_validation_selection(self):
        # Synthetic mechanisms verify the controller, not ARC capability.
        calls=[]
        def good(train,inputs,budget):
            calls.append(budget);return {'predictions':inputs,'attempted':min(3,budget)}
        def bad(train,inputs,budget):
            calls.append(budget);return {'predictions':[((9,),) for _ in inputs],'attempted':min(4,budget)}
        def abstain(train,inputs,budget):
            calls.append(budget);return {'predictions':[None for _ in inputs],'attempted':min(2,budget)}
        train=[([[1]],[[1]]),([[2]],[[2]]),([[3]],[[3]])]
        with patch('ix_zero.adaptive_grid.SOLVERS',{'a':good,'b':bad,'c':abstain}):
            r=solve(train,[[[4]]],budget=90)
        self.assertEqual(r['selected'],['a']);self.assertEqual(r['predictions'],[((4,),)])
        self.assertLessEqual(r['attempted'],90);self.assertEqual(r['fold_scores']['b']['wrong'],3)
        self.assertEqual(sum(v['attempted'] for v in r['trace']),r['attempted'])

    def test_conflicting_full_fit_abstains(self):
        def a(train,inputs,budget):return {'predictions':inputs,'attempted':1}
        def b(train,inputs,budget):return {'predictions':inputs if len(train)<3 else [((9,),)],'attempted':1}
        with patch('ix_zero.adaptive_grid.SOLVERS',{'a':a,'b':b}):
            r=solve([([[1]],[[1]]),([[2]],[[2]]),([[3]],[[3]])],[[[4]]],budget=100)
        self.assertEqual(r['selected'],['a','b']);self.assertEqual(r['predictions'],[None])

    def test_no_positive_validation(self):
        r=solve([([[1]],[[1]]),([[2]],[[2]])],[[[3]]],budget=1)
        self.assertEqual(r['predictions'],[None]);self.assertEqual(r['attempted'],0)

if __name__=='__main__':unittest.main()

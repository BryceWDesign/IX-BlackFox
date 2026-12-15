"""Finite experimental reasoning and transferable acquisition procedures.

Predictions of competing hypotheses are not observations. The experiment
callback supplies observations; a unique survivor is provisional. The search
language for probe valuation is deliberately finite and its limitations matter.
"""
from collections import Counter
from functools import lru_cache
from itertools import product
from .adaptive import digest
from .structural import data


class WorkLimit(Exception):
    pass


class ProbeSpace:
    """A finite collection of predicted outcomes, indexed by candidate and probe.

    No truth labels are needed to construct an experimental policy. A missing
    prediction must not be encoded as a valid observed outcome.
    """
    def __init__(self, hypotheses, predictions, *, costs=None):
        self.hypotheses = tuple(hypotheses)
        if not 2 <= len(self.hypotheses) <= 32 or len(set(self.hypotheses)) != len(self.hypotheses):
            raise ValueError('2..32 distinct hypothesis identifiers required')
        if not 1 <= len(predictions) <= 64:
            raise ValueError('1..64 authorized probes required')
        self.probes = tuple(data(p) for p in predictions)
        if len(set(self.probes)) != len(self.probes):
            raise ValueError('duplicate probe')
        self.columns = tuple(tuple(data(v) for v in row) for row in predictions.values())
        if any(len(row) != len(self.hypotheses) for row in self.columns):
            raise ValueError('one prediction per hypothesis per probe')
        self.costs = tuple((costs or {}).get(p, 1) for p in predictions)
        if any(type(c) is not int or not 1 <= c <= 1000 for c in self.costs):
            raise ValueError('positive integral probe costs required')
        self.full = tuple(range(len(self.hypotheses)))

    def groups(self, active, probe):
        out = {}
        for i in active:
            out.setdefault(self.columns[probe][i], []).append(i)
        return {k: tuple(v) for k, v in out.items()}

    def options(self, active):
        return [p for p in range(len(self.probes)) if len(self.groups(active, p)) > 1]

    def features(self, active, probe):
        n = len(active)
        sizes = tuple(map(len, self.groups(active, probe).values()))
        # All coordinates are normalized integers; no platform float summation.
        return (1000 * max(sizes) // n, 1000 * sum(s*s for s in sizes) // (n*n),
                1000 * (n-len(sizes)) // n, 1000 * self.costs[probe] // max(self.costs))

    def exact_policy(self, *, work):
        """Synthesize an executable conditional experiment tree; count expansions.

        Minimize worst cumulative probe cost, then summed cost over hypotheses.
        The objective assumes every retained hypothesis is initially possible;
        a policy is not proof that one of them describes reality.
        """
        if type(work) is not int or work < 1:
            raise ValueError('positive planning grant required')
        used = 0
        choices = []

        @lru_cache(maxsize=None)
        def solve(active):
            nonlocal used
            if len(active) <= 1:
                return 0, 0, ('leaf', active)
            best = None
            options = []
            for p in self.options(active):
                used += 1
                if used > work:
                    raise WorkLimit
                groups = self.groups(active, p)
                branches = [(y, solve(group)) for y, group in groups.items()]
                if any(v is None for _, v in branches):
                    continue
                c = self.costs[p]
                worst = c + max(v[0] for _, v in branches)
                total = c*len(active) + sum(v[1] for _, v in branches)
                tree = ('ask', p, tuple((y, v[2]) for y, v in branches))
                options.append((p, worst, total))
                item = (worst, total, p, tree)
                if best is None or item[:3] < best[:3]:
                    best = item
            if best is None:
                return None
            choices.append((active, tuple(options)))
            return best[0], best[1], best[3]

        try:
            result = solve(self.full)
        except WorkLimit:
            return {'status':'budget', 'work':work, 'tree':None, 'examples':[]}
        if result is None:
            return {'status':'indistinguishable', 'work':used, 'tree':None, 'examples':[]}
        examples = []
        for active, options in choices:
            best = min((worst,total) for _,worst,total in options)
            examples.append(tuple((self.features(active,p), (worst,total)==best) for p,worst,total in options))
        return {'status':'constructed', 'work':used, 'tree':result[2],
                'worst_cost':result[0], 'total_cost':result[1], 'examples':examples}

    def investigate(self, measure, *, queries, cost, strategy=None, tree=None):
        if any(type(v) is not int or v < 0 for v in (queries,cost)):
            raise ValueError('nonnegative experiment grants required')
        active = self.full; journal = []; spent = 0
        for _ in range(queries):
            if len(active) <= 1:
                break
            options = [p for p in self.options(active) if spent+self.costs[p] <= cost]
            if not options:
                break
            if tree is not None:
                if tree[0] != 'ask' or tree[1] not in options:
                    break
                p = tree[1]
            else:
                p = min(options, key=lambda p: (score(strategy, self.features(active,p)),p))
            observed = data(measure(self.probes[p])); spent += self.costs[p]
            groups = self.groups(active,p)
            new = groups.get(observed, ())
            journal.append({'probe':self.probes[p], 'observed':observed, 'before':len(active),'after':len(new),'cost':self.costs[p]})
            active = new
            if tree is not None:
                tree = dict(tree[2]).get(observed)
                if tree is None:
                    break
        status = 'provisional' if len(active)==1 else 'representation_conflict' if not active else 'insufficient_discrimination' if not self.options(active) else 'resource_limit'
        return {'status':status, 'survivors':[self.hypotheses[i] for i in active],
                'queries':len(journal), 'cost':spent,'journal':journal,'promoted':False}


def score(program, features):
    """Evaluate an acquired bounded integer valuation expression.

    The program is a linear composition of partition features, not a stored
    target answer. None is the conventional largest-bucket greedy control.
    """
    if program is None:
        return features[0]
    if len(program)!=4 or any(type(w) is not int or abs(w)>4 for w in program):
        raise ValueError('invalid acquisition procedure')
    return sum(w*x for w,x in zip(program,features))


class AcquisitionMemory:
    """Construct and retain a reusable probe valuation from prior policy search.

    This is restricted program induction over four authored primitives. The
    learner constructs coefficients and combinations; it cannot invent a new
    primitive, prove an arbitrary policy correct, or self-certify improvement.
    """
    def __init__(self):
        self.program = None; self.records = []; self.examples = []; self.work = 0

    def develop(self, spaces, *, policy_work, synthesis_work):
        if any(type(v) is not int or v<1 for v in (policy_work,synthesis_work)):
            raise ValueError('positive development grants required')
        examples=[]; used=0; policies=[]
        for s in spaces:
            if used>=policy_work:
                break
            result=s.exact_policy(work=policy_work-used);used+=result['work']
            policies.append({k:v for k,v in result.items() if k!='examples'})
            examples.extend(result['examples'])
        self.work+=used
        if not examples:
            return {'status':'no_development_evidence','work':used,'program':None}
        # Construct valuations rather than use a named fixed policy list.
        # Each comparison counts one feature-vector evaluation.
        programs=sorted(product(range(-2,3),repeat=4), key=lambda w:(sum(map(abs,w)),w))
        best=None; evaluated=0; per=sum(len(row) for row in examples)
        for w in programs:
            if not any(w):continue
            if evaluated+per>synthesis_work:break
            evaluated+=per
            misses=0
            for row in examples:
                values=[score(w,x) for x,_ in row]; m=min(values)
                # Ambiguous ties are penalized if any tied option is suboptimal.
                misses+=int(any(v==m and not good for v,(_,good) in zip(values,row)))
            rank=(misses,sum(map(abs,w)),w)
            if best is None or rank<best:best=rank
        self.work+=evaluated
        if best is None:
            return {'status':'synthesis_budget','work':used+evaluated,'program':None}
        self.program=best[2]; self.examples=examples
        record={'status':'constructed_provisional','program':self.program,'policy_search_work':used,'synthesis_work':evaluated,'development_decisions':len(examples),'development_misses':best[0],'policies':policies,'digest':digest(self.program)}
        self.records.append(record)
        return record

"""Alternative counterexample refinement for predictive semantic grounding.

Keep the original prefix-expanding learner available. This variant first
localizes a disagreement through executable experiments on learned state
representatives, then adds a distinguishing suffix. No hidden state oracle.
If the refinement is unavailable, fall back to prefix expansion. Both paths
use the same measurements, auditing, grants, concepts and planning API.
"""
from .predictive_grounding import GroundingEpisode, ResourceStop, MeasurementConflict


class RefinedGroundingEpisode(GroundingEpisode):
    """Adaptive suffix discovery with conservative prefix fallback."""

    def _refine(self, model, counterexample, callback, grant):
        actual = self.cache[counterexample]; predicted = model.trace(counterexample)
        # Only the first divergent observation matters. Later actions could
        # unnecessarily grow the state-access prefixes and query horizon.
        first = next(i for i, (y, z) in enumerate(zip(actual, predicted)) if y != z)
        w = counterexample[:first]
        reps = {}
        for prefix in sorted(self.prefixes, key=len):
            grant.tick(); self.search_work += 1
            reps.setdefault(model.state(prefix), prefix)
        chosen = None; tried = []
        if len(reps) == len(model.outputs) and w:
            lo, hi = 0, len(w); left = actual[first]; right = predicted[first]
            # Find an adjacent change in observed suffix consequence. The
            # endpoints differ even when the sequence of outcomes is not monotone.
            while hi - lo > 1:
                mid = (lo + hi) // 2
                query = reps[model.state(w[:mid])] + w[mid:]
                if len(query) > grant.horizon or any(query[:j] in self.audit_inputs for j in range(len(query)+1)):
                    break
                y = self._measure(query, callback, grant)[-1]
                tried.append({'index': mid, 'experiment': query, 'outcome': y})
                if y == left:
                    lo = mid
                else:
                    hi, right = mid, y
            if hi-lo == 1 and left != right:
                suffix = w[hi:]
                if suffix and suffix not in self.suffixes:
                    # Keep the observation-table experiment set suffix-closed.
                    additions = [suffix[i:] for i in range(len(suffix)-1,-1,-1)
                                 if suffix[i:] not in self.suffixes]
                    # A proposed suffix may itself be beyond the grant; do not
                    # force it if prefix expansion is the available alternative.
                    if all(len(p)+1+len(s) <= grant.horizon for p in self.prefixes for s in additions):
                        self.suffixes.extend(additions); chosen = suffix
                        self._record('localized_distinction', counterexample=counterexample,
                                     first_divergence=w, suffix=suffix, added=additions, probes=tried)
        if chosen is None:
            self._add_prefixes(w)
            self._record('prefix_fallback', counterexample=counterexample,
                         first_divergence=w, probes=tried)

    def learn(self, callback, grant):
        if self.invalid or self.scope is not None or self.promoted is not None:
            raise ValueError('invalid, frozen or promoted episode; use a fresh revision')
        self.candidate = None; self.status = 'investigating'
        try:
            while True:
                model = self._table(callback, grant); self.rounds += 1
                bad = None
                for w, y in self.cache.items():
                    grant.tick(); self.search_work += 1
                    if model.trace(w) != y:
                        bad = w; break
                if bad is None:
                    bad = self._challenge(model, callback, grant)
                if bad is None:
                    self.candidate = model; self.status = 'candidate'; self.reason = 'development challenges consistent; independent audit required'
                    if model.behavior_digest() in self.rejected_candidates:
                        self.status = 'rejected_hypothesis'; self.reason = 'previously contradicted hypothesis; seek fresh discriminating evidence or alternative representation'
                    self._record('candidate', model=model.record()); return self.report()
                self._record('counterexample', experiment=bad, prediction=model.trace(bad), observation=self.cache[bad])
                self._refine(model, bad, callback, grant)
        except ResourceStop as exc:
            self.status = 'resource_exhausted'; self.reason = str(exc)
        except MeasurementConflict as exc:
            self.invalid = True; self.status = 'measurement_conflict'; self.reason = str(exc)
        self._record('stop', status=self.status, reason=self.reason)
        return self.report()

    def restart(self, *, seed=0):
        if not self.invalid and self.status != 'withdrawn':
            raise ValueError('restart requires withdrawn or conflicting episode')
        return type(self)(f'{self.key}/revision-{self.revision + 1}', self.actions,
                          seed=seed, probes=self.probes, prior_suffixes=self.suffixes)

"""Model-derived experimental questions about context and interventions.

An audited source and explicit axes permit only finite input interventions.
The learner proposes contrasts without a host-supplied target field or answer.
Observed effects apply to tested pairs only, not arbitrary causal graphs.
"""
from copy import deepcopy
from itertools import product, combinations
from . import structural as st
from .adaptive import digest
from .predictive_grounding import ResourceStop


class ResearchAgenda:
    def __init__(self):
        self.offers={};self.findings=[];self.tried=set()

    def offer(self,memory,key,axes):
        if key not in memory.episodes:raise ValueError('register measurement source first')
        if key in self.offers:raise ValueError('one immutable grant per source')
        if type(axes) not in (tuple,list) or not 1<=len(axes)<=6:raise ValueError('bounded intervention axes required')
        clean=[];total=1
        for axis in axes:
            if type(axis) not in (tuple,list) or not 1<=len(axis)<=16:raise ValueError('bounded nonempty intervention axis')
            row=tuple(dict.fromkeys(st.data(v) for v in axis));clean.append(row);total*=len(row)
        if total>4096:raise ValueError('intervention space exceeds grant')
        self.offers[key]=tuple(clean)
        return {'key':key,'authorized_combinations':total,'target_question':None}

    def investigate(self,memory,measure,*,work,queries):
        if type(work) is not int or not 1<=work<=100000 or type(queries) is not int or not 4<=queries<=32:raise ValueError('bounded contrast grant')
        # Revisit a quarantined contrast in its original authorized scope.
        # Unrelated successful observations cannot clear this uncertainty.
        for key,axes in sorted(self.offers.items()):
            e=memory.episodes[key];m=memory.models.get(key);x=e.get('suspect_input')
            if not e['suspect'] or m is None or not m['active'] or type(x) is not tuple or len(x)!=len(axes) or any(v not in a for v,a in zip(x,axes)) or x in e['audit_inputs']:continue
            p=st.evaluate(m['term'],x,{});votes=[]
            for _ in range(3):
                try:votes.append(st.data(measure(key,x)))
                except (ResourceStop,OSError,ValueError,TypeError):votes.append(None)
            event={'key':key,'model_scope':digest(m['scope']),'field':None,'input':x,'prediction':p,'observations':votes,'work':1,'queries':3,'comparison_checks':0}
            if None not in votes and len(set(votes))==1 and votes[0]!=p:
                event['recovery']=memory.challenge(key,x,votes[0]);event['status']='persistent_contradiction'
            elif p is not None and votes.count(p)==3:
                e['suspect']=False;e.pop('suspect_input',None);event['status']='contrast_rechecked'
            else:event['status']='quarantined_contrast'
            self.findings.append(deepcopy(event));return event
        # A two-context contrast requires four observations. No actual outcome
        # enters the selection of a proposed question.
        best=None;used=0;scanned=0
        for key,axes in sorted(self.offers.items()):
            m=memory.models.get(key);e=memory.episodes[key]
            if m is None or not m['active'] or e['suspect']:continue
            scope=digest(m['scope']);banned=e['audit_inputs'];counts={}
            for finding in self.findings:
                if finding['key']==key and finding['model_scope']==scope:
                    i=finding['field'];counts[i]=counts.get(i,0)+1
            # Reuse one prediction table rather than repeatedly execute the
            # program for every candidate experiment. Every prediction counted.
            preds={}
            for x in product(*axes):
                if x in banned:continue
                if used>=work:break
                preds[x]=memory.predict(key,x);used+=1
            for i,axis in enumerate(axes):
                if len(axis)<2:continue
                groups={}
                for x,p in preds.items():
                    if p is None:continue
                    groups.setdefault(x[:i]+x[i+1:],{})[x[i]]=(x,p)
                for lo,hi in combinations(axis,2):
                    pairs=[]
                    for context,rows in groups.items():
                        scanned+=1
                        if scanned>100000:break
                        if lo not in rows or hi not in rows:continue
                        (x,a),(z,b)=rows[lo],rows[hi];pairs.append((x,z,a,b))
                    # Pair two contexts of the same intervention. Prefer a
                    # predicted context dependence, then untested fields and
                    # previously unmeasured combinations. Use no hidden label.
                    same=[p for p in pairs if p[2]==p[3]];different=[p for p in pairs if p[2]!=p[3]]
                    choices=[]
                    if same and different:choices.append((same[0],different[0],True))
                    for subset in (different,same):
                        if len(subset)>=2:choices.append((subset[0],subset[1],False))
                    for p,q,modulated in choices:
                        xs=(p[0],p[1],q[0],q[1]);identity=(key,scope,i,xs)
                        if identity in self.tried:continue
                        rank=(int(modulated),-counts.get(i,0),sum(x not in e['rows'] for x in xs))
                        if best is None or rank>best[0]:best=(rank,identity,(p[2],p[3],q[2],q[3]))
                    if scanned>100000:break
                if scanned>100000:break
            if scanned>100000 or used>=work:break
        if best is None:return {'status':'no_eligible_contrast','work':used,'comparison_checks':scanned,'queries':0}
        _,identity,predictions=best;key,scope,i,xs=identity;self.tried.add(identity)
        # Record the question before the first measurement. A denial cannot
        # become a fabricated observation or be retried without a new grant.
        event={'key':key,'model_scope':scope,'field':i,'inputs':xs,'predicted':predictions,'question':'Does the same permitted input change affect the outcome differently in two contexts?','work':used,'comparison_checks':scanned,'observations':[],'queries':0}
        for x in xs:
            event['queries']+=1
            try:event['observations'].append(st.data(measure(key,x)))
            except (ResourceStop,OSError,ValueError,TypeError):event['observations'].append(None)
        ys=event['observations']
        if None in ys:
            event['status']='measurement_unavailable'
            disagreements=[j for j,y in enumerate(ys) if y is not None and y!=predictions[j]]
            if disagreements:
                memory.episodes[key]['suspect']=True;memory.episodes[key]['suspect_input']=xs[disagreements[0]];event['status']='quarantined_contrast'
        else:
            actual=(ys[0]!=ys[1],ys[2]!=ys[3]);expected=(predictions[0]!=predictions[1],predictions[2]!=predictions[3])
            event.update(observed_effects=actual,predicted_effects=expected,context_dependent=actual[0]!=actual[1],status='supported_contrast' if tuple(ys)==predictions else 'model_disagreement')
            # If a contrast conflicts with the model, obtain two repeat checks
            # on that same permitted input, before deciding whether to reopen.
            if tuple(ys)!=predictions and queries>=6:
                j=next(j for j,y in enumerate(ys) if y!=predictions[j]);x=xs[j];votes=[ys[j]]
                for _ in range(2):
                    event['queries']+=1
                    try:votes.append(st.data(measure(key,x)))
                    except (ResourceStop,OSError,ValueError,TypeError):votes.append(None)
                event['repeat_observations']=votes
                if None not in votes and len(set(votes))==1:
                    event['recovery']=memory.challenge(key,x,votes[0]);event['status']='persistent_contradiction'
                elif votes.count(predictions[j])>=2 and all(y==p for k,(y,p) in enumerate(zip(ys,predictions)) if k!=j):event['status']='isolated_disagreement'
                else:
                    # Unresolved contradictions revoke current predictive
                    # authority. Do not treat a noisy observation as truth.
                    memory.episodes[key]['suspect']=True;memory.episodes[key]['suspect_input']=x;event['status']='quarantined_contrast'
            elif tuple(ys)!=predictions:
                memory.episodes[key]['suspect']=True;memory.episodes[key]['suspect_input']=xs[next(j for j,y in enumerate(ys) if y!=predictions[j])];event['status']='quarantined_contrast'
        self.findings.append(deepcopy(event));return event

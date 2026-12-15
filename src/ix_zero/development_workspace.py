"""Integrated experimental development workspace.

Hosts authorize measurements and register observers. The workspace originates
bounded experiment requests; it never executes a proposed action implicitly.
Checkpoints replay the same learner commands and recorded observations, without
recontacting the environment. The host retains authority over effects.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
from .adaptive import Authority, canonical, digest
from .adaptive_workspace import AdaptiveWorkspace
from .continuous_cli import Session as ContinuousSession
from .grounding_cli import Session as GroundingSession
from .predictive_grounding import ResourceStop
from .developmental_inquiry import AcquisitionMemory, ProbeSpace
from .semantic_bridge import SemanticBridge, contingent_plan
from .numeric_bridge import NumericBridge

ERRORS=(ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,OSError,ResourceStop,RecursionError)


class DevelopmentWorkspace:
    def __init__(self,measure,authority,*,journal_limit=40_000_000):
        if authority is not None and not isinstance(authority,Authority):raise TypeError('host registry required')
        if type(journal_limit) is not int or journal_limit<1024:raise ValueError('journal limit')
        self.measure=measure;self.authority=authority;self.journal_limit=journal_limit;self.journal=[];self.journal_bytes=0;self.exhausted=False;self._measurements=None
        self.grounding=GroundingSession(lambda x:self._observe('trajectory',x),authority)
        self.continuous=ContinuousSession(lambda x:self._observe('transition',x),authority,journal_limit=journal_limit)
        self.adaptive=None if authority is None else AdaptiveWorkspace(authority,journal_limit=journal_limit)
        self.language=None;self.numeric={};self.acquisition=AcquisitionMemory()

    def _observe(self,kind,x):
        if self._measurements is None:raise ValueError('measurement outside recorded request')
        item={'kind':kind,'input':json.loads(canonical(x))}
        # Keep a record even when the host denies or fails an observation.
        try:
            y=json.loads(canonical(self.measure(kind,deepcopy(x))))
            item['observed']=y
            return y
        except ERRORS as exc:
            item['error']=str(exc);item['error_type']=type(exc).__name__;raise
        finally:self._measurements.append(item)

    def _auth(self):
        if self.authority is None:raise ValueError('host-only authority required')
        return self.authority

    def execute(self,request):
        req=json.loads(canonical(request));cmd=req['command']
        if cmd=='diagnose':return self.diagnose()
        if cmd=='ledger':return deepcopy(self.journal)
        if cmd=='language_compile':return self.language.compile(req['input'],partial=req.get('partial',False))
        if cmd=='numeric_predict':return {'prediction':self.numeric[req['name']].predict(req['state'],req['words'])}
        if cmd=='numeric_plan':return self.numeric[req['name']].plan(req['start'],req['goal'],**req['grant'])
        if cmd=='belief_plan':
            e=self.grounding.episode
            if e is None or e.promoted is None:return {'status':'unverified_world_model','policy':None}
            m=e.promoted;starts=[i for i,y in enumerate(m.outputs) if y==self._data(req['observation'])]
            goals=[i for i,y in enumerate(m.outputs) if y==self._data(req['goal_observation'])]
            if not starts or not goals:return {'status':'unknown_observation_or_goal','policy':None}
            return contingent_plan(m,starts,goals,**req['grant'])
        if self.exhausted or self.journal_bytes+len(canonical(req))+8192>self.journal_limit:raise ValueError('journal grant exhausted')
        self._measurements=[];entry={'request':req}
        try:
            result=self._dispatch(req);entry['result_sha256']=digest(result);return result
        except ERRORS as exc:
            entry['error']=str(exc);entry['error_type']=type(exc).__name__;raise
        finally:
            entry['measurements']=self._measurements;self._measurements=None;self.journal.append(entry);self.journal_bytes+=len(canonical(entry))
            if self.journal_bytes>self.journal_limit:self.exhausted=True

    @staticmethod
    def _data(x):
        from .structural import data
        return data(x)

    def _dispatch(self,req):
        cmd=req['command']
        if cmd in ('grounding','continuous','adaptive'):
            # Historical interfaces remain available without a second set of
            # evidence semantics. Disallow nested filesystem side effects.
            inner=req['request'];action=inner['command']
            if action in ('save','save_ledger','save_checkpoint','load'):raise ValueError('use workspace checkpoint')
            target=getattr(self,cmd)
            if target is None:raise ValueError('host authority required')
            result=target.execute(inner)
            if cmd=='grounding' and action in ('begin','restart'):self.language=None
            return result
        if cmd=='language_begin':
            if self.language is not None:raise ValueError('existing language episode; explicit new grounding episode required')
            self.language=SemanticBridge(self.grounding.episode,expansion=req.get('expansion',1));return self.language.report()
        if cmd=='language_fit':return self.language.fit(req['demonstrations'],work=req['work'])
        if cmd=='language_freeze':return self.language.freeze()
        if cmd=='language_audit':return self.language.audit(self._auth(),req['receipts'])
        if cmd=='language_challenge':return {'retained':self.language.challenge(req['input'],req['observed'])}
        if cmd=='numeric_begin':
            name=req['name']
            if name in self.numeric and self.numeric[name].current():raise ValueError('existing current bridge')
            self.numeric[name]=NumericBridge(self.continuous.memory,name);return self.numeric[name].report()
        if cmd=='numeric_search':return self.numeric[req['name']].search(work=req['work'])
        if cmd=='numeric_freeze':return self.numeric[req['name']].freeze()
        if cmd=='numeric_audit':return self.numeric[req['name']].audit(self._auth(),req['receipts'])
        if cmd=='numeric_challenge':return {'retained':self.numeric[req['name']].challenge(req['input'],req['observed'])}
        if cmd=='develop_acquisition':
            spaces=[]
            for row in req['spaces']:
                keys=tuple(self._data(x[0]) for x in row['probes']);predictions={k:x[1] for k,x in zip(keys,row['probes'])}
                if len(keys)!=len(predictions):raise ValueError('duplicate probe')
                spaces.append(ProbeSpace(row['hypotheses'],predictions,costs={k:x[2] for k,x in zip(keys,row['probes'])}))
            return self.acquisition.develop(spaces,**req['grant'])
        if cmd=='advance':return self.advance(req['grant'])
        raise ValueError('unknown development command')

    def diagnose(self):
        issues=[];e=self.grounding.episode
        if e is not None:
            if e.promoted is None:
                issues.append({'scope':'grounding','cause':e.status,'evidence':e.report(),'next':'learn' if e.scope is None and not e.invalid and e.candidate is None else 'host_audit_or_revision'})
            elif self.language is not None:
                l=self.language
                if not l.valid():issues.append({'scope':'language','cause':'stale_dependency','next':'new_grounding_and_language_evidence'})
                elif l.status=='candidate' and len(l.candidates)>1:issues.append({'scope':'language','cause':'competing_interpretations','next':'discriminating_demonstration','evidence':l.report()})
                elif l.status!='audited':issues.append({'scope':'language','cause':l.status,'next':'host_audit_or_development','evidence':l.report()})
        for name,epoch in sorted(self.continuous.memory.episodes.items()):
            if epoch.status=='audited' and len(self.continuous.memory.active.get(name,{}))<epoch.schema[2]*len(epoch.schema[3]):
                b=self.numeric.get(name)
                if b is None or not b.current():issues.append({'scope':'numeric','name':name,'cause':'unresolved_transition_components','next':'translate_to_structural_search','evidence':epoch.report()})
                elif not b.report()['complete']:issues.append({'scope':'numeric','name':name,'cause':b.status,'next':'structural_investigation_or_audit','evidence':b.report()})
        return {'issues':issues,'acquisition_program':self.acquisition.program,'acquisition_status':'development_only' if self.acquisition.program is not None else 'not_constructed','claim':'bounded evidence-linked diagnosis; not general introspection'}

    def advance(self,grant):
        """Choose a pending investigation from existing evidence, under a host grant."""
        q=grant.get('queries',1);work=grant.get('work',100000);probe_work=grant.get('probe_work',4096)
        if any(type(v) is not int or v<1 for v in (q,work,probe_work)) or q>32 or work>10_000_000 or probe_work>100000:raise ValueError('bounded advance grant')
        # This scheduler is intentionally narrow. It originates a useful next
        # inquiry within an existing episode, not arbitrary lifelong goals.
        strategy=self.acquisition.program if grant.get('experimental_strategy') is True else None
        l=self.language
        if l is not None and l.valid() and l.status=='candidate' and l.scope is None and len(l.candidates)>1:
            results=[];remaining=work;remaining_probes=probe_work
            for _ in range(q):
                count=min(256,remaining_probes//len(l.candidates))
                if count<1:break
                # Reserve the worst-case number of candidate evaluations; the
                # proposal method may use fewer. No unmetered repeated scan.
                remaining_probes-=count*len(l.candidates)
                x=l.propose(limit=count,strategy=strategy)
                if x is None:break
                before=l.work;y=self._observe('language_demonstration',x);r=l.fit([(x,y)],work=remaining);remaining-=l.work-before;results.append(r)
                if remaining<=0 or r['status']!='candidate':break
            if results:return {'chosen':'linguistic_inquiry','results':results,'next':'host_audit_or_further_development','work':work-remaining,'probe_evaluations_reserved':probe_work-remaining_probes,'experimental_strategy':strategy is not None}
        m=self.continuous.memory
        for name,epoch in sorted(m.episodes.items()):
            if epoch.status!='audited' or len(m.active.get(name,{}))==epoch.schema[2]*len(epoch.schema[3]):continue
            b=self.numeric.get(name)
            if b is None or not b.current():b=NumericBridge(m,name);self.numeric[name]=b
            if b.status=='audited' or b.scope is not None:continue
            if b.status=='unexplored':return {'chosen':'cross_representation_search','name':name,'report':b.search(work=work)}
            x=b.propose(work=probe_work,strategy=strategy)
            if x is not None:
                y=self._observe('transition',x);ok=b.add(x,y)
                return {'chosen':'cross_representation_inquiry','name':name,'retained':ok,'report':b.search(work=work) if ok else b.report()}
        return {'chosen':None,'status':'no_eligible_inquiry','diagnosis':self.diagnose()}

    def save(self,path):
        if self.exhausted:raise ValueError('oversized journal cannot be checkpointed')
        payload={'format':1,'journal':self.journal};head=digest(payload);p=Path(path)
        fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.ixzero-development-')
        try:
            with os.fdopen(fd,'wb') as f:f.write(canonical({'payload':payload,'sha256':head})+b'\n');f.flush();os.fsync(f.fileno())
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return head

    @classmethod
    def load(cls,path,measure,authority,*,expected_head=None,journal_limit=40_000_000):
        p=Path(path)
        if p.stat().st_size>journal_limit+8192:raise ValueError('checkpoint size')
        record=json.loads(p.read_bytes());payload=record['payload'];head=digest(payload)
        if payload['format']!=1 or head!=record['sha256'] or expected_head is not None and expected_head!=head:raise ValueError('checkpoint integrity')
        ws=cls(measure,authority,journal_limit=journal_limit)
        for entry in payload['journal']:
            source=iter(entry['measurements']);failed=[]
            def replay(kind,x):
                row=next(source,None)
                if row is None or row['kind']!=kind or digest(row['input'])!=digest(x):failed.append(True);raise ValueError('measurement replay mismatch')
                if 'error' in row:
                    types={e.__name__:e for e in ERRORS};raise types[row['error_type']](row['error'])
                return deepcopy(row['observed'])
            ws.measure=replay
            try:ws.execute(entry['request'])
            except ERRORS:
                if 'error' not in entry:raise
            if failed or next(source,None) is not None or digest(ws.journal[-1])!=digest(entry):raise ValueError('journal replay mismatch')
        ws.measure=measure
        return ws

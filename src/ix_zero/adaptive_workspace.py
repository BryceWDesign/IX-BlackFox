"""Journaled host interface for adaptive episodes and dependency-aware reuse.

Host authority configuration and resource grants are outside learned programs.
A checkpoint is replayed through the same receipt verification, not trusted as
an executable or as an authenticated statement of externally observed truth.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
from .adaptive import Authority, Episode, canonical, digest
from . import structural as st


class AdaptiveWorkspace:
    def __init__(self, authority, *, evaluation_limit=250000, journal_limit=20_000_000):
        if not isinstance(authority,Authority):raise TypeError('host authority required')
        if type(evaluation_limit) is not int or evaluation_limit<1 or type(journal_limit) is not int or journal_limit<1:
            raise ValueError('host resource limits')
        self.authority=authority;self.evaluation_limit=evaluation_limit;self.journal_limit=journal_limit
        self.episodes={};self.models={};self.stale=set();self.events=[];self.revocations=[]

    def active(self):
        return {k:v for k,v in self.models.items() if v is not None}

    def withdraw(self, key):
        pending={key};withdrawn=[]
        while pending:
            k=min(pending);pending.remove(k)
            if self.models.get(k) is None:continue
            self.models[k]=None;withdrawn.append(k)
            pending.update(n for n,v in self.active().items() if k in v['dependencies'])
        for n,e in self.episodes.items():
            if set(withdrawn)&set(e.library):self.stale.add(n)
        self.revocations.extend(withdrawn)
        return withdrawn

    def execute(self, request):
        req=json.loads(canonical(request));cmd=req['command']
        if cmd=='inventory':
            return {'models':deepcopy(self.models),'episodes':{k:{'stale':k in self.stale,'evaluations':v.used,'hypotheses':len(v.archive),'revision':v.revision,'development_observations':len(v.observed)} for k,v in self.episodes.items()},'revocations':list(self.revocations),'actual_source_independence_verified':False,'grant_per_command':self.evaluation_limit}
        if cmd=='predict':
            model=self.models.get(req['model']);return {'value':None if model is None else st.evaluate(model['term'],req['input'],self.active()),'claim':'scope-limited extrapolation, not verification on this input'}
        if cmd=='history':return deepcopy(self.episodes[req['key']].history)
        if cmd=='diagnose':return {**self.episodes[req['key']].diagnose(),'stale':req['key'] in self.stale}
        # Meter journal growth before mutating. The host may enlarge its grant
        # or archive old episodes externally, rather than imposing a key count.
        if len(canonical(self.events))+len(canonical(req))+1>self.journal_limit:raise ValueError('journal resource grant exhausted')
        key=req.get('key')
        if cmd=='begin':
            if key in self.episodes:raise ValueError('episode already exists')
            ep=Episode(key,req['train'],self.active() if req.get('reuse',True) else {})
            self.episodes[key]=ep;r={'episode':key,'available_productions':list(ep.library)}
        elif cmd=='challenge':
            name=req['model'];model=self.models[name];x=st.data(req['input']);y=st.data(req['observed'])
            p=None if model is None else st.evaluate(model['term'],x,self.active());r={'prediction':p,'observed':y,'withdrawn':self.withdraw(name) if p!=y else []}
        else:
            ep=self.episodes[key]
            if key in self.stale:raise ValueError('episode depends on withdrawn knowledge; start a new episode')
            if cmd in ('search','query'):
                grant=req['grant']
                if type(grant) is not int or not 1<=grant<=self.evaluation_limit:raise ValueError('evaluation grant exceeds host limit')
                r=ep.search(grant,**({'methods':tuple(req['methods'])} if 'methods' in req else {})) if cmd=='search' else ep.propose(req.get('pool'),grant)
            elif cmd=='observe':
                ep.add(req['rows']);withdrawn=[]
                for name,model in list(self.active().items()):
                    if model['scope']['episode']!=key:continue
                    c=model['scope']['component']
                    if any(st.evaluate(model['term'],x,ep.library)!=(st.data(y) if c is None else st.data(y)[c] if type(st.data(y)) is tuple and c<len(y) else None) for x,y in req['rows']):
                        withdrawn.extend(self.withdraw(name))
                r={'observations':len(ep.observed),'withdrawn':withdrawn}
            elif cmd=='freeze':r=ep.freeze(component=req.get('component'))
            elif cmd=='reopen':ep.reopen();r={'reopened':True}
            elif cmd=='audit':
                r=ep.audit(self.authority,req['receipts']);withdrawn=[]
                for name,model in list(self.active().items()):
                    if self.models[name] is None or model['scope']['episode']!=key or model['scope']['component']!=r['scope']['component']:continue
                    for observed in r['evidence']:
                        votes=set(observed['votes'].values())
                        if len(votes)==1 and st.evaluate(model['term'],observed['input'],self.active())!=next(iter(votes)):
                            withdrawn.extend(self.withdraw(name));break
                r['withdrawn']=withdrawn
                if r['promoted']:
                    c=r['scope']['component'];model=ep.promoted if c is None else ep.components[c]
                    model_id=digest(r['scope']);self.models[model_id]=deepcopy(model);r['model_id']=model_id
            else:raise ValueError('unknown adaptive command')
        self.events.append(req)
        return deepcopy(r)

    def _fingerprint_inventory(self):
        inventory=self.execute({'command':'inventory'});inventory.pop('grant_per_command');return inventory

    def save(self, path):
        path=Path(path);payload={'format':1,'events':self.events,'inventory':self._fingerprint_inventory()}
        fd,name=tempfile.mkstemp(dir=path.parent,prefix='.ixzero-adaptive-')
        try:
            with os.fdopen(fd,'wb') as f:f.write(canonical({'payload':payload,'sha256':digest(payload)})+b'\n')
            os.replace(name,path)
            return digest(payload)
        finally:
            if os.path.exists(name):os.unlink(name)

    @classmethod
    def load(cls,path,authority,expected_head=None,**limits):
        w=cls(authority,**limits);p=Path(path)
        # Checkpoint includes inventory in addition to metered journal bytes.
        if p.stat().st_size>4*w.journal_limit:raise ValueError('checkpoint exceeds host grant')
        record=json.loads(p.read_bytes());payload=record['payload']
        if payload['format']!=1 or digest(payload)!=record['sha256'] or expected_head is not None and expected_head!=record['sha256']:raise ValueError('checkpoint integrity or retained head mismatch')
        for request in payload['events']:w.execute(request)
        if digest(w._fingerprint_inventory())!=digest(payload['inventory']):raise ValueError('checkpoint replay mismatch')
        return w

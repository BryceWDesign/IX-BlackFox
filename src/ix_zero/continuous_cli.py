"""Host-mediated continual semantic inquiry; JSON lines on stdin/stdout.

The host explicitly authorizes and measures interventions, supplies independent
signed audit receipts and sets resource grants. No external code execution.
Checkpoints replay measured command histories, not executable serialized objects.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from .adaptive import Authority, canonical, digest
from .continuous_semantics import ContinuousMemory

MUTATIONS={'begin','advance','monitor','reinvestigate','challenge','abandon','freeze','audit'}
ERRORS=(ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,OSError)


class Session:
    def __init__(self,measure,authority=None,*,journal_limit=50_000_000):
        if type(journal_limit) is not int or journal_limit<1024:raise ValueError('journal byte grant')
        self.memory=ContinuousMemory();self.measure=measure;self.authority=authority;self.journal=[];self.journal_limit=journal_limit;self.journal_bytes=0;self.exhausted=False
        self._observations=None

    def _measure(self,raw):
        record={'input':json.loads(canonical(raw))}
        try:
            # The response is serialized immediately to break aliasing with a host object.
            y=json.loads(canonical(self.measure(raw)));record['observed']=y
        except ERRORS as exc:
            record['error']=str(exc);self._observations.append(record)
            raise ValueError(str(exc)) from exc
        self._observations.append(record);return y

    def execute(self,req):
        req=json.loads(canonical(req));cmd=req['command']
        if cmd not in MUTATIONS:return self._dispatch(req)
        # Reserve an explicit maximum for serialized evidence before each action.
        # Each observation is a bounded world. For audit, receipts are in req.
        q=req.get('grant',{}).get('queries',12 if cmd=='advance' else 4 if cmd=='monitor' else 6 if cmd=='reinvestigate' else 0) if cmd in ('advance','monitor','reinvestigate') else 0
        if type(q) is not int or not 0<=q<=128:raise ValueError('invalid observation grant')
        allowance=len(canonical(req))+8192+q*40000
        if self.exhausted or self.journal_bytes+allowance>self.journal_limit:raise ValueError('journal resource grant exhausted; start a separately authorized larger session')
        self._observations=[];entry={'request':req}
        try:
            result=self._dispatch(req);entry['result_sha256']=digest(result);return result
        except ERRORS as exc:
            entry['error']=str(exc);raise
        finally:
            entry['measurements']=self._observations;self._observations=None
            self.journal.append(entry);self.journal_bytes+=len(canonical(entry))
            if self.journal_bytes>self.journal_limit:self.exhausted=True

    def _dispatch(self,req):
        cmd=req['command'];m=self.memory
        if cmd=='begin':return m.begin(req['name'],req['train'],**req.get('options',{})).report()
        if cmd=='predict':return {'value':m.predict(req['state'],req['words']),'partial_prior_predictions':m.predict_parts(req['state'],req['words']),'claim':'finite scoped predictions; partial priors may require current-epoch revalidation'}
        if cmd=='monitor':return m.monitor(req['name'],self._measure,**req.get('grant',{}))
        if cmd=='reinvestigate':return m.reinvestigate(req['name'],self._measure,**req.get('grant',{}))
        if cmd=='challenge':return {'withdrawals':m.challenge(req['input'],req['observed'])}
        if cmd=='invariants':return m.invariants(req['name'])
        if cmd=='plan':return m.plan(req['start'],req['goal'],**req.get('options',{}))
        if cmd=='ledger':return m.ledger()
        if cmd=='save_ledger':
            with Path(req['path']).open('x',encoding='utf-8',newline='\n') as f:json.dump(m.ledger(),f,allow_nan=False);f.write('\n')
            return {'saved':True,'claim':'evidence export; not a trusted-state import'}
        if cmd=='save_checkpoint':return {'head':self.save(req['path'])}
        if cmd=='abandon':m.abandon(req['name']);return {'abandoned':True}
        e=m.episodes[req['name']]
        if cmd=='advance':return e.advance(self._measure,**req['grant'])
        if cmd=='report':return e.report()
        if cmd=='freeze':return e.freeze()
        if cmd=='audit':return e.audit(self.authority,req['receipts'],**req.get('options',{}))
        raise ValueError('unknown continuous command')

    def save(self,path):
        if self.exhausted:raise ValueError('oversized journal cannot be checkpointed')
        p=Path(path);payload={'format':1,'journal':self.journal,'state':digest(self.memory.ledger())};head=digest(payload)
        fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.ixzero-continuous-')
        try:
            with os.fdopen(fd,'wb') as f:f.write(canonical({'payload':payload,'sha256':head})+b'\n')
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return head

    @classmethod
    def load(cls,path,measure,authority=None,*,expected_head=None,journal_limit=50_000_000):
        p=Path(path)
        if p.stat().st_size>journal_limit+8192:raise ValueError('checkpoint exceeds journal grant')
        record=json.loads(p.read_bytes());payload=record['payload'];head=digest(payload)
        if payload['format']!=1 or head!=record['sha256'] or expected_head is not None and expected_head!=head:raise ValueError('checkpoint integrity or retained head mismatch')
        s=cls(measure,authority,journal_limit=journal_limit)
        for entry in payload['journal']:
            if entry['request']['command'] not in MUTATIONS:raise ValueError('checkpoint contains non-journal command')
            observed=iter(entry['measurements']);mismatch=[]
            def replay(raw):
                row=next(observed,None)
                if row is None or digest(row['input'])!=digest(raw):mismatch.append(True);raise ValueError('measurement replay mismatch')
                if 'error' in row:raise ValueError(row['error'])
                return row['observed']
            s.measure=replay
            try:s.execute(entry['request'])
            except ERRORS:pass
            if mismatch or next(observed,None) is not None or digest(s.journal[-1])!=digest(entry):raise ValueError('checkpoint command replay mismatch')
        if digest(s.memory.ledger())!=payload['state']:raise ValueError('checkpoint state replay mismatch')
        s.measure=measure;return s


def serve(source,sink,authority=None,*,checkpoint=None,expected_head=None,journal_limit=50_000_000):
    def emit(x):print(json.dumps(x,allow_nan=False),file=sink,flush=True)
    def measure(raw):
        emit({'event':'experiment_request','input':raw});line=source.readline()
        if not line:raise ValueError('host closed measurement channel')
        r=json.loads(line)
        if not isinstance(r,dict) or set(r)!={'observed'}:raise ValueError('host denied or did not supply measurement')
        return r['observed']
    session=Session.load(checkpoint,measure,authority,expected_head=expected_head,journal_limit=journal_limit) if checkpoint else Session(measure,authority,journal_limit=journal_limit)
    for line in source:
        try:emit({'event':'result','result':session.execute(json.loads(line))})
        except ERRORS as e:emit({'event':'error','error':str(e)})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--authority',help='host-only JSON registry with key_hex and roots');p.add_argument('--checkpoint');p.add_argument('--expected-head');p.add_argument('--journal-limit',type=int,default=50_000_000);a=p.parse_args();auth=None
    if a.authority:
        r=json.loads(Path(a.authority).read_text(encoding='utf-8'));auth=Authority({n:(bytes.fromhex(v['key_hex']),v['roots']) for n,v in r.items()})
    serve(sys.stdin,sys.stdout,auth,checkpoint=a.checkpoint,expected_head=a.expected_head,journal_limit=a.journal_limit)

if __name__=='__main__':main()

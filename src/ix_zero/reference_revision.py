"""Evidence-derived repair procedures for contradictory executable references.

A successful audited repair contributes an edit operator, not a target answer.
Previously learned edit operators get priority on future investigations, with
bounded generic fallback. All repaired notebooks require a fresh audit.
"""
from collections import Counter
from copy import deepcopy
from . import structural as st
from .adaptive import digest, canonical
from .reference_learning import ReferenceEpisode, UNARY, BINARY, grant
from .predictive_grounding import ResourceStop


def paths(t, path=()):
    yield path,t
    op=t[0]
    if op in ('arg','const'):return
    start=2 if op=='call' else 1
    for i in range(start,len(t)):
        yield from paths(t[i],path+(i,))


def replace(t,path,new):
    if not path:return new
    out=list(t);out[path[0]]=replace(out[path[0]],path[1:],new);return tuple(out)


def applicable(t,edit):
    if edit[0]=='operator' and t[0]==edit[1]:return (edit[2],*t[1:])
    if edit[0]=='offset' and t[0]=='const' and type(t[1]) is int:
        v=st.checked(t[1]+edit[1]);return ('const',v) if v is not None else None
    return None


def generic(t):
    if t[0] in BINARY:return [('operator',t[0],o) for o in sorted(BINARY-{t[0]})]
    if t[0] in UNARY:return [('operator',t[0],o) for o in sorted(UNARY-{t[0]})]
    if t[0]=='const' and type(t[1]) is int:return [('offset',v) for v in (-3,-2,-1,1,2,3)]
    return []


class RevisionExperience:
    """Record edits from independently scoped, successful notebook repairs."""
    def __init__(self):self.records={};self.edits=None
    def record(self,episode):
        if self.edits is not None or episode.key in self.records or len(self.records)>=128 or episode.status not in ('audited','rejected','no_repair'):
            raise ValueError('fresh completed revision study required')
        self.records[episode.key]=deepcopy(episode.edit if episode.status=='audited' else None)
    def freeze(self):
        if self.edits is not None or len(self.records)<6:raise ValueError('six previous revision studies required')
        c=Counter(v for v in self.records.values() if v is not None)
        self.edits=tuple(sorted(c,key=lambda e:(-c[e],repr(e))))[:32]
        return {'edits':self.edits,'counts':[(e,c[e]) for e in self.edits],'studies':len(self.records),'identity':digest(self.records)}


class ReferenceRevision:
    """Attempt to recover a note that failed developmental checking.

    Original bytes and dependencies are retained. Revisions are proposals,
    not source statements. No audit labels are available to the repair search.
    """
    def __init__(self,source,*,edits=()):
        if not isinstance(source,ReferenceEpisode) or source.status not in ('no_supported_explanation','ambiguous_or_incomplete','audit_rejected','work_exhausted') or not source.rows:
            raise ValueError('failed reference investigation with observations required')
        self.key=source.key;self.target=source.target;self.pool=source.pool
        self.rows=deepcopy(source.rows);self.audit_inputs=set(source.audit_inputs)
        self.notes=[source._note(b) for b in source._bundles(source.target)]
        self.notes=sorted(self.notes,key=digest)[:32]
        self.edits=tuple(edits);self.status='investigating';self.program=None;self.note=None;self.edit=None;self.scope=None;self.work=0;self.queries=0;self.history=[];self.rejected=set()
        if len(self.edits)>32 or any(type(e) is not tuple or not (len(e)==3 and e[0]=='operator' and (e[1] in BINARY and e[2] in BINARY or e[1] in UNARY and e[2] in UNARY) and e[1]!=e[2] or len(e)==2 and e[0]=='offset' and type(e[1]) is int and e[1] in (-3,-2,-1,1,2,3)) for e in self.edits):raise ValueError('invalid edit inventory')
    def predict_program(self,program,x):return st.evaluate(program[self.target]['term'],x,program,fuel=4096)
    def proposals(self):
        # Apply experience-derived edit types first, without storing source
        # argument positions or target task identities. Then generic fallback.
        for phase in ('learned','generic'):
            for note in self.notes:
                for name,entry in sorted(note['definitions'].items()):
                    t=entry['term']
                    for path,node in paths(t):
                        for e in self.edits if phase=='learned' else generic(node):
                            new=applicable(node,e)
                            if new is not None:
                                p=deepcopy(note['definitions']);p[name]['term']=replace(t,path,new)
                                yield p,note,e,name,path,phase
    def search(self,measure,*,work,queries):
        grant(work,100000);grant(queries,128)
        if self.status not in ('investigating','no_repair','rejected'):raise ValueError('revision not eligible')
        startw,startq=self.work,self.queries
        # Gather a common minimum of six new/retained development examples.
        # The same grant is used for learned and generic repair modes.
        for x in self.pool:
            if len(self.rows)>=6 or self.queries-startq>=queries:break
            if x in self.rows or x in self.audit_inputs:continue
            self.queries+=1
            try:self.rows[x]=st.data(measure(self.key,x))
            except (ResourceStop,ValueError,TypeError,OSError):self.history.append({'denied':x})
        if len(self.rows)<6:self.status='no_repair';return self.report()
        seen=set(self.rejected)
        for p,note,e,name,path,phase in self.proposals():
            if self.work-startw+len(self.rows)>work:break
            key=digest(p)
            if key in seen:continue
            seen.add(key);self.work+=len(self.rows)
            if all(self.predict_program(p,x)==y for x,y in self.rows.items()):
                self.program=p;self.note=note;self.edit=e;self.status='candidate';self.history.append({'edit':e,'concept':name,'path':path,'phase':phase,'program':key});return self.report()
        self.status='no_repair';return self.report()
    def report(self):
        return {'status':self.status,'work':self.work,'queries':self.queries,'development':list(self.rows.items()),'edit':self.edit,'program':self.program,'source_notebook':self.note,'history':deepcopy(self.history)}
    def freeze(self):
        if self.status!='candidate' or self.scope is not None:raise ValueError('revision candidate required')
        self.scope={'kind':'reference_revision','key':self.key,'program':digest(self.program),'source':digest(self.note),'development':digest(list(self.rows.items())),'prior_audit':digest(sorted(self.audit_inputs,key=repr))};self.status='awaiting_audit';return deepcopy(self.scope)
    def audit(self,authority,receipts):
        if self.status!='awaiting_audit' or self.scope['program']!=digest(self.program) or self.scope['source']!=digest(self.note) or self.scope['development']!=digest(list(self.rows.items())):raise ValueError('frozen revision required')
        accepted=authority.verify(receipts,self.scope);xs=set(next(iter(accepted.values())))
        if not 5<=len(xs)<=64 or xs&set(self.pool) or xs&set(self.rows) or xs&self.audit_inputs or any(set(r)!=xs for r in accepted.values()):raise ValueError('fresh disjoint audit required')
        checks=[(x,self.predict_program(self.program,x),[v[x] for v in accepted.values()]) for x in sorted(xs,key=repr)]
        good=all(p is not None and all(p==y for y in ys) for _,p,ys in checks);self.audit_inputs.update(xs)
        self.history.append({'audit':checks,'scope':deepcopy(self.scope),'promoted':good});self.scope=None
        if good:self.status='audited'
        else:self.status='rejected';self.rejected.add(digest(self.program));self.program=None;self.edit=None;self.note=None
        return {'promoted':good,'checks':checks,'actual_source_independence_verified':False}
    def predict(self,x):return self.predict_program(self.program,st.data(x)) if self.status=='audited' else None
    def challenge(self,x,y):
        x,y=st.data(x),st.data(y)
        if self.status!='audited' or x in self.audit_inputs:raise ValueError('fresh current revision challenge required')
        p=self.predict(x)
        if p==y:return {'retained':True,'prediction':p}
        self.history.append({'contradiction':x,'prediction':p,'observed':y,'old_program':self.program});self.rejected.add(digest(self.program));self.program=None;self.edit=None;self.note=None;self.rows={x:y};self.status='investigating';return {'retained':False,'prediction':p}

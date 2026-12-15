"""Evidence-preserving initiative extension of the developmental workspace."""
from .adaptive import digest
from .development_workspace import DevelopmentWorkspace
from .initiative import integer, monitor_probe, objective
from .predictive_grounding import Grant, ResourceStop
from .semantic_bridge import SemanticBridge


class InitiativeWorkspace(DevelopmentWorkspace):
    """A host grants a bounded cycle, not a prescribed experiment or answer.

    The older command and journal format is retained. The added commands are
    journaled by the inherited dispatcher, including measurement denials.
    """
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.monitor_counts={};self.meanings={};self.grounding_generation=0;self.stalled_inquiry=None

    def _dispatch(self,req):
        cmd=req['command']
        if cmd=='grounding' and req['request']['command'] in ('begin','restart'):
            result=super()._dispatch(req);self.grounding_generation+=1;return result
        if cmd=='objective':
            e=self.grounding.episode
            if 'goal_observation' not in req:
                question={'requested_method':req.get('requested_method'),'observation':req['observation'],'question':'What observable outcome is the actual objective, independently of the proposed method?'}
                if req.get('clarify') is not True:return {'status':'objective_clarification_required','request':question,'executed':False}
                try:answer=self._observe('objective_clarification',question)
                except ResourceStop:return {'status':'objective_clarification_denied','executed':False}
                if not isinstance(answer,dict) or set(answer)!={'goal_observation'}:return {'status':'objective_still_unknown','executed':False}
                req={**req,'goal_observation':answer['goal_observation']}
            if e is None or e.promoted is None:return {'status':'unverified_world_model','next':'acquire_and_audit_model','executed':False}
            return objective(e.promoted,req)
        if cmd=='interpret':
            e=self.grounding.episode
            if e is None or e.promoted is None:return {'status':'unverified_world_model','actions':None,'next':'acquire_and_audit_model'}
            probe=SemanticBridge(e);tokens,history=probe.input(req['input'])
            l=self.language
            if l is not None and l.valid():
                result=l.compile(req['input'])
                if result['status']!='unknown_vocabulary':return result
                known=set.intersection(*(set(dict(c[1])) for c in l.candidates))
            else:result={'status':'unlearned_language','actions':None};known=set()
            unknown=sorted(set(tokens)-known)
            for token in unknown:
                key=self._meaning_key(token)
                self.meanings.setdefault(key,{'history':history,'bridge':None})
            if len(tokens)==1 and unknown:
                bridge=self.meanings[self._meaning_key(tokens[0])]['bridge']
                if bridge is not None and bridge.valid() and bridge.status=='audited':return bridge.compile(req['input'])
            result.update(unknown_tokens=unknown,next='investigate_meaning_with_fresh_demonstrations_and_audit')
            return result
        if cmd in ('meaning_freeze','meaning_audit'):
            bridge=self.meanings[self._meaning_key(req['token'])]['bridge']
            if bridge is None or not bridge.valid() or bridge.episode is not self.grounding.episode:raise ValueError('no current meaning candidate')
            if cmd=='meaning_freeze':
                bridge.freeze();bridge.scope.update({'grounding_episode':self.grounding.episode.key,'workspace_generation':self.grounding_generation,'meaning_token':req['token']});return dict(bridge.scope)
            # One-token concept scopes do not certify unseen composition with
            # other lexical workspaces. Audit cannot promote cross-word rules.
            if bridge.scope is None:raise ValueError('freeze current meaning first')
            receipts=req['receipts'];accepted=self._auth().verify(receipts,bridge.scope)
            if any(any(t!=req['token'] for t in bridge.input(x)[0]) for rows in accepted.values() for x in rows):raise ValueError('single-concept audit required')
            return bridge.audit(self._auth(),receipts)
        if cmd=='initiative_tick':return self.initiative_tick(req['grant'])
        return super()._dispatch(req)

    def _meaning_key(self,token):
        e=self.grounding.episode
        if e is None or e.promoted is None or type(token) is not str or not token:raise ValueError('current model and token required')
        return self.grounding_generation,e.key,digest(e.promoted.record()),token

    def _investigate_meaning(self,work,probe_work):
        e=self.grounding.episode
        if e is None or e.promoted is None:return None
        current=(self.grounding_generation,e.key,digest(e.promoted.record()))
        for key,record in sorted(self.meanings.items()):
            if key[:3]!=current:continue
            token=key[3];bridge=record['bridge']
            if bridge is None:
                bridge=SemanticBridge(e,expansion=self.language.expansion if self.language is not None and self.language.valid() else 1)
                if self.language is not None:bridge.audits.update(self.language.audits)
                for prior in self.meanings.values():
                    other=prior['bridge']
                    if other is not None:bridge.audits.update(other.audits)
                record['bridge']=bridge
            if not bridge.valid() or bridge.scope is not None or bridge.status in ('audited','audit_rejected'):continue
            if not bridge.rows:
                options=[((token,),record['history']),((token,),())]+[((token,),(a,)) for a in bridge.model.actions]
                x=next((v for v in options if v not in bridge.audits),None)
            elif bridge.status=='candidate':
                count=min(256,probe_work//len(bridge.candidates))
                x=bridge.propose(limit=count) if count else None
                if x is None:continue
            elif bridge.status=='budget':
                # Resume from actual retained development observations, not a
                # new audit. The caller may supply a larger authorized grant.
                return {'initiative':'meaning_refit','token':token,'report':bridge.fit([],work=work)}
            else:continue
            if x is None:continue
            try:y=self._observe('language_demonstration',x)
            except ResourceStop:return {'initiative':'meaning_inquiry','token':token,'status':'measurement_denied','input':x}
            return {'initiative':'meaning_inquiry','token':token,'input':x,'report':bridge.fit([(x,y)],work=work),'next':'further_inquiry_or_fresh_audit'}
        return None

    def initiative_tick(self,grant):
        queries=integer(grant['queries'],1,32,'queries');actions=integer(grant['actions'],1,100_000,'actions')
        work=integer(grant['work'],1,10_000_000,'work');horizon=integer(grant['horizon'],1,128,'horizon')
        probe_work=integer(grant.get('probe_work',4096),1,100_000,'probe work')
        e=self.grounding.episode
        # Use existing cognitive machinery first; never silently reuse sealed
        # audit evidence as training evidence or promote a provisional model.
        l=self.language;m=self.continuous.memory
        pending_language=l is not None and l.valid() and l.status=='candidate' and l.scope is None and len(l.candidates)>1
        pending_numeric=any(ep.status=='audited' and len(m.active.get(n,{}))<ep.schema[2]*len(ep.schema[3]) and (self.numeric.get(n) is None or not self.numeric[n].current() or self.numeric[n].status!='audited' and self.numeric[n].scope is None) for n,ep in m.episodes.items())
        # A no-progress result is remembered. A later generic tick can use
        # another mechanism instead of retrying the same unproductive request.
        # Any changed diagnosis or larger grant permits another attempt.
        signature=digest({'diagnosis':self.diagnose(),'queries':queries,'work':work,'probe_work':probe_work}) if pending_language or pending_numeric else None
        if signature is not None and signature!=self.stalled_inquiry:
            result=self.advance({'queries':queries,'work':work,'probe_work':probe_work})
            self.stalled_inquiry=digest({'diagnosis':self.diagnose(),'queries':queries,'work':work,'probe_work':probe_work}) if result.get('chosen') is None else None
            return {'initiative':'continue_investigation','result':result,'next':'try_other_eligible_inquiry' if result.get('chosen') is None else 'continue_or_audit'}
        if grant.get('allow_meaning') is True:
            result=self._investigate_meaning(work,probe_work)
            if result is not None:return result
        if e is None:return {'initiative':None,'status':'no_active_environment'}
        if e.invalid or e.status=='withdrawn':
            if grant.get('allow_revision') is not True:return {'initiative':None,'status':'revision_authorization_required'}
            report=self._dispatch({'command':'grounding','request':{'command':'restart','seed':e.revision+1}})
            return {'initiative':'reopen_grounding','report':report,'next':'fresh_learning_then_independent_audit'}
        if e.promoted is None:
            if e.scope is not None or e.candidate is not None:return {'initiative':None,'status':'awaiting_independent_audit_or_further_evidence'}
            if grant.get('allow_revision') is not True:return {'initiative':None,'status':'learning_authorization_required'}
            report=super()._dispatch({'command':'grounding','request':{'command':'learn','grant':{'queries':queries,'actions':actions,'work':work,'horizon':horizon}}})
            return {'initiative':'grounding_inquiry','report':report}
        if grant.get('allow_monitor') is not True:return {'initiative':None,'status':'monitor_authorization_required'}
        model=e.promoted;key=(self.grounding_generation,e.key,digest(model.record()));counts=self.monitor_counts.setdefault(key,{})
        if work<2:return {'initiative':None,'status':'monitor_budget','work':0}
        w,used=monitor_probe(model,e.audit_inputs,counts,horizon=min(horizon,actions),work=work-1)
        if w is None:return {'initiative':None,'status':'no_eligible_monitor_probe','work':used}
        # Host executes only a permitted resettable experiment and can deny it.
        try:retained=e.monitor(w,self.grounding.callback,Grant(1,actions,work-used,horizon))
        except ResourceStop:return {'initiative':'monitor','status':'measurement_denied_or_exhausted','experiment':w,'selection_work':used}
        s=model.initial
        for a in w:
            counts[(s,a)]=counts.get((s,a),0)+1;s=model.transitions[s][model.actions.index(a)]
        return {'initiative':'monitor','experiment':w,'retained':retained,'selection_work':used,'report':e.report(),'next':'continue_monitoring' if retained else 'reopen_investigation'}

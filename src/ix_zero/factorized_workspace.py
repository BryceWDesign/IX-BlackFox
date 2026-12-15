"""Development workspace with an opt-in conditional inference mode."""
from .cognitive_workspace import CognitiveWorkspace
from .factorized_inquiry import FactorizedMemory
from .research_agenda import ResearchAgenda
from .contextual_bridge import ContextualBridge
from .method_learning import MethodMemory
from copy import deepcopy

class FactorizedWorkspace(CognitiveWorkspace):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.inquiry=FactorizedMemory();self.agenda=ResearchAgenda();self.context=None;self.methods=MethodMemory()

    def _dispatch(self,req):
        cmd=req['command']
        if cmd=='method_study':
            eligible=[(k,e) for k,e in self.inquiry.episodes.items() if e['state']=='audited' and not e['suspect'] and len(e['rows'])>=12 and k not in self.methods.identities]
            if not eligible:return {'status':'no_eligible_prior_experience'}
            key,e=min(eligible,key=lambda p:p[0]);return self.methods.study(key,list(e['rows'].items()),work=req['work'])
        if cmd=='method_construct':return self.methods.construct()
        if cmd=='method_confirm':return self.methods.confirm()
        if cmd=='method_inventory':return {'status':self.methods.status,'program':self.methods.program,'training':len(self.methods.training),'confirmation':len(self.methods.confirmation)}
        if cmd=='context_begin':
            if self.context is not None and self.context.episode is self.grounding.episode and self.context.valid():raise ValueError('existing current contextual lexicon')
            self.context=ContextualBridge(self.grounding.episode,req['tokens'],expansion=req.get('expansion',1));return self.context.report()
        if cmd.startswith('context_'):
            if self.context is None or self.context.episode is not self.grounding.episode:return {'status':'stale_or_missing_context','actions':None}
            if cmd=='context_tick':return self.context.tick(lambda x:self._observe('context_demonstration',x),work=req['work'],queries=req['queries'])
            if cmd=='context_freeze':return self.context.freeze()
            if cmd=='context_audit':return self.context.audit(self._auth(),req['receipts'])
            if cmd=='context_compile':return self.context.compile(req['input'])
            if cmd=='context_challenge':return self.context.challenge(req['input'],req['observed'])
            if cmd=='context_inventory':return self.context.report()
        if cmd=='agenda_offer':return self.agenda.offer(self.inquiry,req['key'],req['axes'])
        if cmd=='agenda_tick':return self.agenda.investigate(self.inquiry,self._measurement,work=req['work'],queries=req['queries'])
        if cmd=='agenda_inventory':return {'offers':deepcopy(self.agenda.offers),'findings':deepcopy(self.agenda.findings)}
        return super()._dispatch(req)

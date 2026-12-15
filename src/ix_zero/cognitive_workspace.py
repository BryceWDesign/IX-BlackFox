"""Unified initiative and experience-derived structural inquiry interface."""
from copy import deepcopy
from .initiative_workspace import InitiativeWorkspace
from .transfer_inquiry import InquiryMemory
from .initiative import integer


class CognitiveWorkspace(InitiativeWorkspace):
    """All measurements pass through the existing replayable workspace journal.

    The host registers authorized measurement sources and possible inputs, not
    their laws or target values. A generic development cycle selects a source
    and next observation. The host alone controls measurement and audit access.
    """
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.inquiry=InquiryMemory()

    def _measurement(self,key,x):
        return self._observe('structural_measurement',{'source':key,'input':x})

    def _dispatch(self,req):
        cmd=req['command']
        if cmd=='inquiry_register':return self.inquiry.register(req['key'],req['pool'],reuse=req.get('reuse','abstract'))
        if cmd=='inquiry_freeze':return self.inquiry.freeze(req['key'])
        if cmd=='inquiry_audit':return self.inquiry.audit(req['key'],self._auth(),req['receipts'])
        if cmd=='inquiry_challenge':return self.inquiry.challenge(req['key'],req['input'],req['observed'])
        if cmd=='inquiry_predict':return {'prediction':self.inquiry.predict(req['key'],req['input']),'world_verified':False}
        if cmd=='inquiry_objective':return self.inquiry.objective(req['key'],req['goal'],req['axes'],req.get('choices',{}),work=req['work'])
        if cmd=='inquiry_inventory':
            return {'models':deepcopy(self.inquiry.models),'sources':{k:{'status':e['state'],'queries':e['queries'],'work':e['work'],'suspect':e['suspect'],'observations':len(e['rows'])} for k,e in self.inquiry.episodes.items()}}
        if cmd=='initiative_tick' and req['grant'].get('allow_structural_inquiry') is True:
            grant=req['grant'];integer(grant['queries'],1,32,'queries');integer(grant['work'],1,2_000_000,'work');result=self.inquiry.tick(self._measurement,work=grant['work'],queries=min(16,grant['queries']))
            if result['status']!='no_eligible_inquiry':return {'initiative':'structural_inquiry','result':result}
            # Alternate with other cognition. Only use idle monitoring when no
            # existing grounding or continuous investigation is pending.
            if grant.get('allow_monitor') is True and grant['queries']>=3 and not self.diagnose()['issues']:
                result=self.inquiry.monitor(self._measurement,queries=min(16,grant['queries']))
                if result['status']!='no_current_law':return {'initiative':'structural_monitor','result':result}
        return super()._dispatch(req)

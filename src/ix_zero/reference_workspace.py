"""Reference learning integrated into the developmental measurement journal."""
from .factorized_workspace import FactorizedWorkspace
from .reference_learning import ReferenceEpisode, ReferenceExperience


class ReferenceWorkspace(FactorizedWorkspace):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.references={};self.reference_experience=ReferenceExperience()

    def _dispatch(self,req):
        cmd=req['command']
        if cmd=='reference_register':
            key=req['key']
            if key in self.references or len(self.references)>=128:raise ValueError('fresh reference episode required')
            mode=req.get('policy','cost')
            if mode not in ('cost','acquired'):raise ValueError('unknown reference policy')
            if mode=='acquired' and self.reference_experience.policy is None:raise ValueError('freeze prior experience first')
            self.references[key]=ReferenceEpisode(key,req['target'],req['catalog'],req['pool'],policy=self.reference_experience.policy if mode=='acquired' else None)
            return self.references[key].report()
        if cmd=='reference_record':return self.reference_experience.record(self.references[req['key']])
        if cmd=='reference_policy_freeze':return self.reference_experience.freeze()
        if cmd.startswith('reference_'):
            e=self.references[req['key']]
            if cmd=='reference_supply':return e.supply(req['ids'],lambda k:self._observe('reference_read',{'episode':e.key,'id':k}),byte_budget=req['byte_budget'])
            if cmd=='reference_tick':return self._reference_tick(e,req['grant'])
            if cmd=='reference_freeze':return e.freeze()
            if cmd=='reference_audit':return e.audit(self._auth(),req['receipts'])
            if cmd=='reference_predict':return {'prediction':e.predict(req['input']),'world_verified':False}
            if cmd=='reference_challenge':return e.challenge(req['input'],req['observed'])
            if cmd=='reference_inventory':return e.report()
        if cmd=='initiative_tick' and req['grant'].get('allow_reference_inquiry') is True:
            eligible=[e for e in self.references.values() if e.status in ('investigating','reopened','audit_rejected','work_exhausted')]
            if eligible:
                e=min(eligible,key=lambda v:(v.bytes,v.queries,v.key))
                return {'initiative':'reference_inquiry','result':self._reference_tick(e,req['grant'])}
        return super()._dispatch(req)

    def _reference_tick(self,e,grant):
        return e.tick(lambda k:self._observe('reference_read',{'episode':e.key,'id':k}),
                      lambda k,x:self._observe('reference_measurement',{'source':k,'input':x}),
                      byte_budget=grant['byte_budget'],queries=grant['queries'],work=grant['work'])

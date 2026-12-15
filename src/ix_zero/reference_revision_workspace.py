"""Journaled reference revision and transfer of acquired edit operators."""
from .reference_workspace import ReferenceWorkspace
from .reference_revision import ReferenceRevision,RevisionExperience

class ReferenceRevisionWorkspace(ReferenceWorkspace):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.revisions={};self.revision_experience=RevisionExperience()
    def _dispatch(self,req):
        cmd=req['command']
        if cmd=='revision_reference_begin':
            key=req['key'];mode=req.get('mode','generic')
            if key in self.revisions or mode not in ('generic','acquired'):raise ValueError('fresh reference revision required')
            if mode=='acquired' and self.revision_experience.edits is None:raise ValueError('freeze previous repair experience first')
            self.revisions[key]=ReferenceRevision(self.references[key],edits=self.revision_experience.edits if mode=='acquired' else ());return self.revisions[key].report()
        if cmd=='revision_reference_policy':return self.revision_experience.freeze()
        if cmd.startswith('revision_reference_'):
            e=self.revisions[req['key']]
            if cmd=='revision_reference_tick':return e.search(lambda k,x:self._observe('reference_measurement',{'source':k,'input':x}),work=req['work'],queries=req['queries'])
            if cmd=='revision_reference_freeze':return e.freeze()
            if cmd=='revision_reference_audit':return e.audit(self._auth(),req['receipts'])
            if cmd=='revision_reference_predict':return {'prediction':e.predict(req['input']),'world_verified':False}
            if cmd=='revision_reference_challenge':return e.challenge(req['input'],req['observed'])
            if cmd=='revision_reference_record':return self.revision_experience.record(e)
            if cmd=='revision_reference_inventory':return e.report()
        return super()._dispatch(req)

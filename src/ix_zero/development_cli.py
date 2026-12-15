"""Host-mediated developmental cognition, using JSON lines and scoped receipts."""
import argparse
import json
from pathlib import Path
import sys
from .adaptive import Authority
from .development_workspace import ERRORS
from .reference_revision_workspace import ReferenceRevisionWorkspace
from .predictive_grounding import ResourceStop


def serve(source,sink,authority=None,checkpoint=None,expected_head=None):
    def emit(value):print(json.dumps(value,allow_nan=False),file=sink,flush=True)
    def measure(kind,request):
        emit({'event':'experiment_request','kind':kind,'input':request,'host_authorization_required':True})
        line=source.readline(1_000_001)
        if not line or len(line)>1_000_000:raise ResourceStop('measurement denied or too large')
        response=json.loads(line)
        if not isinstance(response,dict) or set(response)!={'observed'}:raise ResourceStop('measurement denied')
        return response['observed']
    ws=ReferenceRevisionWorkspace.load(checkpoint,measure,authority,expected_head=expected_head) if checkpoint else ReferenceRevisionWorkspace(measure,authority)
    while True:
        line=source.readline(1_000_001)
        if not line:return
        if len(line)>1_000_000:emit({'event':'error','error':'command size limit'});return
        try:
            req=json.loads(line)
            result={'head':ws.save(req['path'])} if req['command']=='save_checkpoint' else ws.execute(req)
            emit({'event':'result','result':result})
        except ERRORS as exc:emit({'event':'error','error':str(exc)})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--authority');p.add_argument('--checkpoint');p.add_argument('--expected-head');a=p.parse_args()
    auth=None
    if a.authority:
        r=json.loads(Path(a.authority).read_text(encoding='utf-8'));auth=Authority({n:(bytes.fromhex(v['key_hex']),v['roots']) for n,v in r.items()})
    serve(sys.stdin,sys.stdout,auth,a.checkpoint,a.expected_head)

if __name__=='__main__':main()

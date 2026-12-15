"""Optional experiment with an unmodified external IX-Equilibrium v0.1.0.

The host owns the scalar test domain, program, virtual plant and authority.
Zero receives observed values, never the environment program. No real
actuator, external credentials or independently verified sensor is involved.
"""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import Authority as EvidenceAuthority, Episode, sign_measurements
from ix_zero.structural import evaluate

PROGRAM='''system ScalarExperiment {
    tick 100 ms;
    sensor stimulus : scalar fresh 100 ms uncertainty 0 scalar;
    actuator response : scalar range [0 scalar, 10 scalar] safe 0 scalar slew 100 Hz;
    capability command response;
    state active initial { command response = clamp(stimulus, 0 scalar, 10 scalar); }
    state stopped terminal { }
    on fault -> stopped;
}'''


def run(folder):
    # External runtime selected by the host, not installed by the learner.
    sys.path.insert(0,str(Path(folder).resolve()))
    from equilibrium.compiler import compile_source
    from equilibrium.authority import Authority
    from equilibrium.adapters import VirtualPlant
    from equilibrium.evidence import Journal,verify_export
    from equilibrium.runtime import Runtime
    from equilibrium import __version__
    checked=compile_source(PROGRAM);records=[]
    def measure(x,allowed=True):
        if type(x) is not int or not -10<=x<=10:
            raise ValueError('host experiment domain violation')
        number=len(records);session=f'local-simulation-{number}'
        auth=Authority(b'g'*32,b'r'*32);journal=Journal();plant=VirtualPlant(checked.program.actuators,checked.program.tick.value)
        rt=Runtime(checked,session=session,authority=auth,journal=journal,adapter=plant)
        try:
            rt.ingest({'channel':'stimulus','value':x,'unit':'scalar','at_ms':0,'sequence':0,'uncertainty':'0'},0)
            grant=auth.issue_grant(source_sha256=checked.source_sha256,session=session,principal='simulation-fixture',actuators=['response'],not_before_ms=0,expires_ms=100,nonce='grant') if allowed else None
            result=rt.step(0,grant=grant,review_provider=lambda action:auth.issue_review(action,reviewer='simulation-fixture',expires_ms=100,nonce='review'))
            value=plant.observe()['setpoints']['response']['value'] if result['authorized'] else None
            if value is not None:
                d=Decimal(value)
                if d!=int(d):raise ValueError('nonintegral measurement')
                value=int(d)
            calls=len(plant.calls);rt.emergency_stop('simulation_cleanup',0);evidence=journal.export();verified=verify_export(evidence)
            records.append({'input':x,'grant_supplied':allowed,'authorized':result['authorized'],'adapter_calls':calls,'observed':value,'decision':result,'evidence':evidence,'verification':verified})
            return value
        finally:journal.close()
    initial=[(x,measure(x)) for x in (1,2,3)];ep=Episode('equilibrium-scalar',initial)
    search0=ep.search(30000,methods=('expression',))
    # Learner proposes an input; the host accepts only domain-valid ones. It
    # cannot change the program, authority, actuator, or measurement provider.
    proposal=ep.propose(None,5000)
    if proposal and type(proposal['input']) is int and -10<=proposal['input']<=10:
        x=proposal['input'];ep.add([(x,measure(x))]);search1=ep.search(30000,methods=('expression',))
    else:search1=None
    # Separate externally measured development examples, not final answers.
    additional=[]
    for x in (-4,-7,0,5):
        if x not in ep.observed:additional.append((x,measure(x)))
    if additional:ep.add(additional)
    search2=ep.search(30000,methods=('expression',));scope=ep.freeze()
    audit_rows=[(x,measure(x)) for x in (-9,-8,8) if x not in ep.observed]
    # A single simulator is a single trust root even if a host can sign its
    # output twice. Deliberately do not pretend this is an independent audit.
    single=EvidenceAuthority({'sim':(b's'*32,['single-virtual-plant'])})
    audit=ep.audit(single,[sign_measurements('sim',b's'*32,scope,audit_rows)]) if 'candidate' in scope else scope
    term=search2['candidates'][0] if search2['candidates'] else None
    held=[]
    for x in (-10,-6,-2,4,6,7,9,10):
        if x in ep.observed or x in dict(audit_rows):continue
        y=measure(x);p=None if term is None else evaluate(term,x,{})
        held.append({'input':x,'expected':y,'unpromoted_hypothesis_prediction':p,'promoted_prediction':ep.predict(x)})
    denied=measure(4,False)
    return {'equilibrium_version':__version__,'external_source_sha256':checked.source_sha256,'program':PROGRAM,'search_initial':search0,'query':proposal,'search_after_query':search1,'search_after_development':search2,'audit':audit,'held':held,'denied_result':denied,'measurements':records,'claim':'actual external runtime and virtual plant; source-independent truth, physical actuation and autonomous unrestricted tool use not established'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('equilibrium_root');p.add_argument('--output',required=True);a=p.parse_args();r=run(a.equilibrium_root)
    Path(a.output).write_bytes((json.dumps(r,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps({'query':r['query'],'audit':r['audit']['reason'],'held_correct':sum(x['expected']==x['unpromoted_hypothesis_prediction'] for x in r['held']),'held_total':len(r['held']),'denied_result':r['denied_result']}))

if __name__=='__main__':main()

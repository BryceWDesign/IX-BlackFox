"""Read-only source, historical-preservation and deterministic campaign replay."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.reconstruct_pre_grounding import inventory
from tools.grounding_campaign import campaign as ground_campaign
from tools.grounding_refinement_campaign import campaign as refinement_campaign

R=ROOT/'results/v7_grounding'

def read(p):return json.loads(p.read_bytes())
def canonical(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def require(ok,message):
    if not ok:raise ValueError(message)

def check_sources(protocol):
    for n,h in protocol['source_sha256'].items():
        require(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h,'frozen grounding source: '+n)

def replay(name, expected):
    path=R/(name+'.json');stored=read(path);actual=expected(stored)
    require(canonical(stored)==canonical(actual),'deterministic replay discrepancy: '+name)
    print(name+': exact deterministic replay; '+str(len(stored['cases']))+' worlds')
    return stored

def main():
    entries,_=inventory();print('Pre-grounding v7: '+str(len(entries))+' prior entries preserved (five exact originals retained).')
    p=read(R/'frozen-protocol.json');q=read(R/'refinement-protocol.json');check_sources(p);check_sources(q)
    seen=set();trajectories=0;lexical=0
    for name,key in [('primary','primary_seed'),('confirmation','confirmation_seed')]:
        def execute(stored):
            require((stored['seed'],stored['trials'],stored['held_count'])==(p[key],p['trials_per_family'],p['held_per_world']),'frozen campaign protocol')
            return ground_campaign(p[key],p['trials_per_family'],p['held_per_world'])
        d=replay(name,execute)
        for c in d['cases']:
            k=(c['family'],c['seed']);require(k not in seen,'world repeated');seen.add(k)
            trajectories+=len(c['held'])*len(c['summary']);lexical+=0 if c['lexical'] is None else len(c['lexical']['held'])
    def execute_refinement(stored):
        require((stored['seed'],stored['trials'],stored['held_count'])==(q['seed'],q['trials_per_family'],q['held_per_world']),'frozen refinement protocol')
        return refinement_campaign(q['seed'],q['trials_per_family'],q['held_per_world'])
    d=replay('refinement',execute_refinement)
    for c in d['cases']:
        k=(c['family'],c['seed']);require(k not in seen,'refinement overlaps earlier world');seen.add(k)
        for a in c['arms']:trajectories+=len(a['held'])
    print(f'Grounding evidence: {len(seen)} unique family/seed fixtures; {trajectories} trajectory-arm predictions and {lexical} lexical predictions reproduced.')
    print('Replay checks recorded authored evidence, not general intelligence or real observer independence.')

if __name__=='__main__':main()

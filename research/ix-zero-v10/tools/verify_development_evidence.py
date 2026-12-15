"""Check frozen authored diagnostics without regenerating or overwriting results."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.development_campaign import campaign,summary
from tools.development_challenge import campaign as challenge_campaign
from ix_zero.adaptive import canonical
R=ROOT/'results/v8_development'
def require(v,m):
    if not v:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(replay=False):
    p=json.loads((R/'protocol.json').read_bytes());d=json.loads((R/'campaign.json').read_bytes())
    for name,h in p['source_sha256'].items():
        source=R/'originals'/name if (R/'originals'/name).is_file() else ROOT/name
        require(sha(source)==h,'frozen development source '+name)
    require(sha(R/'campaign.json')==p['result_sha256'],'campaign identity')
    require(d['protocol']==p['protocol'] and summary(d)==d['summary'],'campaign summary')
    require(len(d['language'])==6 and len(d['numeric'])==4 and len(d['planning'])==8 and len(d['acquisition']['runs'])==24,'campaign inventory')
    for kind in ('language','numeric'):
        for r in d[kind]:
            for arm,entry in r['arms'].items():
                rows=entry['rows'];require(len(rows)==48,'heldout count')
                for row in rows:
                    pred=row['prediction'];correct=pred==row['expected'] if kind=='numeric' else pred==row['expected_actions'] and row['predicted_trace']==row['actual_trace']
                    require(row['outcome']==('correct' if correct else 'abstain' if pred is None else 'wrong'),'prediction score')
                for metric in ('correct','wrong','abstain'):require(entry[metric]==sum(row['outcome']==metric for row in rows),'arm count')
    for r in d['acquisition']['runs']:
        for arm,entry in r['arms'].items():
            require(len(entry['rows'])==8,'hypothesis inventory')
            for row in entry['rows']:
                result=row['result'];require(row['correct']==(result['survivors']==[row['target']]),'inquiry score');require(result['queries']==len(result['journal']) and result['cost']==sum(x['cost'] for x in result['journal']),'inquiry grant accounting')
            require(entry['correct']==sum(x['correct'] for x in entry['rows']) and entry['cost']==sum(x['result']['cost'] for x in entry['rows']) and entry['queries']==sum(x['result']['queries'] for x in entry['rows']),'inquiry summary')
    ch=json.loads((R/'challenge.json').read_bytes());cp=json.loads((R/'challenge-protocol.json').read_bytes())
    require(ch['protocol']==cp['protocol'] and sha(R/'challenge.json')==cp['result_sha256'],'challenge identity')
    for name,h in cp['source_sha256'].items():require(sha(ROOT/name)==h,'frozen challenge source '+name)
    require(len(ch['numeric'])==4,'challenge inventory')
    for arm in ch['numeric']:
        require(len(arm['rows'])==32,'challenge heldout count')
        for row in arm['rows']:
            pred=row['prediction'];require(row['outcome']==('correct' if pred==row['expected'] else 'abstain' if pred is None else 'wrong'),'challenge score')
        for metric in ('correct','wrong','abstain'):require(arm[metric]==sum(row['outcome']==metric for row in arm['rows']),'challenge arm score')
    if replay:
        new=campaign();new['summary']=summary(new);require(canonical(new)==canonical(d),'exact authored campaign replay')
        require(canonical(challenge_campaign())==canonical(ch),'exact challenge replay')
    print('Development evidence: 10 language/numeric worlds, 960 heldout arm predictions, 24 acquisition spaces, 8 contingent planning fixtures; 128 challenge predictions; scores verified.'+(' Exact replay passed.' if replay else ''))
    print('Authored diagnostics only; learning-method superiority and independent generalization not established.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--replay',action='store_true');verify(p.parse_args().replay)

"""Check raw structural transfer evidence and restore the frozen first solver.

This verifies inventory, partitions, scores and source identity, not the
honesty or independence of fixture observers.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from ix_zero.adaptive import canonical
from ix_zero.structural import data


def require(condition,message):
    if not condition:raise ValueError(message)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def verify(folder,confirmation):
    directory=ROOT/'results'/folder;protocol=json.loads((directory/'protocol.json').read_bytes());record=json.loads((directory/'campaign.json').read_bytes())
    require(record['protocol']==protocol['protocol'],'protocol identity')
    for path,expected in protocol['source_sha256'].items():
        preserved=directory/'originals'/path
        actual=preserved if preserved.is_file() else ROOT/path
        require(actual.is_file() and sha(actual)==expected,'frozen source mismatch: '+path)
    seeds=[(family,seed) for family,ss in protocol['target_seeds'] for seed in ss]
    require([(r['family'],r['seed']) for r in record['rows']]==seeds,'target inventory')
    require([r['seed'] for r in record['source']]==protocol['source_seeds'],'source inventory')
    pool_n,audit_n,heldout_n=protocol['partition_sizes'];arms=protocol['arms']
    def score(a,pool):
        held=a['heldout'];require(len(held)==heldout_n,'heldout coverage')
        hs={data(r['input']) for r in held};require(len(hs)==heldout_n,'duplicate heldout input')
        require(not hs&pool,'heldout development overlap')
        for row in held:
            p,y=row['prediction'],row['expected'];require(row['outcome']==('correct' if p==y else 'abstain' if p is None else 'wrong'),'incorrect outcome label')
        for k in ('correct','wrong','abstain'):require(a[k]==sum(r['outcome']==k for r in held),'incorrect score count')
        if 'observed' in a:
            xs={data(x) for x,y in a['observed']};require(xs<=pool and len(xs)==len(a['observed'])==a['queries'],'measurement inventory')
            require(a['work']==sum(r['work'] for r in a['reports']),'work accounting')
        audit=a['audit']
        require(a['promoted']==bool(audit and audit['promoted']),'promotion mismatch')
        if audit and 'checks' in audit:
            cs=audit['checks'];ins={data(x) for x,_,_ in cs};require(len(ins)==len(cs)==audit_n and not ins&(hs|pool),'audit partition overlap')
            require(audit['promoted']==all(p is not None and all(y==p for y in votes) for _,p,votes in cs),'audit outcome mismatch')
        if not a['promoted']:require(a['abstain']==heldout_n,'unaudited prediction')
    for row in record['rows']:
        pool=set(map(data,row['pool']));require(len(pool)==pool_n,'development pool inventory')
        require(set(row['arms'])==set(arms),'arm inventory')
        for a in row['arms'].values():score(a,pool)
        if row['fixed_native'] is not None:score(row['fixed_native'],pool)
        # Every arm is evaluated on precisely the same unseen inputs and outputs.
        common=[(r['input'],r['expected']) for r in row['arms'][arms[0]]['heldout']]
        for a in row['arms'].values():require([(r['input'],r['expected']) for r in a['heldout']]==common,'unmatched target')
    if confirmation:
        from tools.transfer_confirmation import summarize,law
        for row in record['rows']:
            for a in row['arms'].values():
                application=a['application'];p=application['result'].get('proposal');goal=application['goal'];axes=application['axes'];x=None if p is None else data(p)
                correct=x is not None and len(x)==len(axes) and all(v in tuple(map(data,axis)) for v,axis in zip(x,axes)) and law(row['family'],x)==goal
                require(application['outcome']==('correct' if correct else 'abstain' if p is None else 'wrong'),'application outcome')
    else:
        from tools.transfer_campaign import summarize
    require(record['summary']==summarize(record['rows']),'summary mismatch')
    print(f'{folder}: {len(seeds)} target tasks, {len(arms)} arms, source and recorded score integrity verified.')
    return record


def replay_initial(workers):
    with tempfile.TemporaryDirectory(prefix='ixzero-transfer-v1-') as tmp:
        dest=Path(tmp);shutil.copytree(ROOT/'ix_zero',dest/'ix_zero',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        shutil.copyfile(ROOT/'results/v8_transfer/originals/ix_zero/transfer_inquiry.py',dest/'ix_zero/transfer_inquiry.py')
        (dest/'tools').mkdir();shutil.copyfile(ROOT/'tools/transfer_campaign.py',dest/'tools/transfer_campaign.py')
        out=dest/'results/v8_transfer';out.mkdir(parents=True)
        for name in ('protocol.json','campaign.json'):shutil.copyfile(ROOT/'results/v8_transfer'/name,out/name)
        subprocess.run([sys.executable,'tools/transfer_campaign.py','--check','--workers',str(workers)],cwd=dest,check=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--replay-initial',action='store_true');p.add_argument('--workers',type=int,default=1);a=p.parse_args()
    verify('v8_transfer',False);verify('v8_transfer_confirmation',True)
    if a.replay_initial:replay_initial(a.workers)
    print('Transfer evidence integrity verified; no general intelligence claim.')

if __name__=='__main__':main()

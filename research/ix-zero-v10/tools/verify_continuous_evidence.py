"""Read-only verification of retained baseline and scored continuous evidence."""
import argparse,hashlib,json,sys
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools.continuous_campaign import campaign,World,FAMILIES
from tools.continuous_world_replay import run as world_replay
from ix_zero.adaptive import canonical
B=ROOT/'results/v7_continuous_baseline';R=ROOT/'results/v7_continuous'
CHANGED={'.github/workflows/ci.yml','README.md','docs/RELEASE_VALIDATION.md','pyproject.toml','results/README.md'}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(x,why):
    if not x:raise ValueError(why)
def baseline():
    manifest=B/'MANIFEST-grounded.sha256';p=json.loads((B/'provenance.json').read_bytes());require(sha(manifest)==p['manifest_sha256'],'baseline manifest hash');seen=set()
    for row in manifest.read_text(encoding='utf-8').splitlines():
        h,n=row[:64],row[66:];path=PurePosixPath(n);require(row[64:66]=='  ' and not path.is_absolute() and '..' not in path.parts and path.as_posix()==n and '\\' not in n and ':' not in n and n not in seen and n!='MANIFEST.sha256','unsafe baseline entry');seen.add(n)
        source=(B/'originals'/n) if n in CHANGED else ROOT/n;require(sha(source)==h,'baseline changed: '+n)
    require(len(seen)==727 and set(p['changed_paths'])==CHANGED,'baseline count');print('Grounded v7 baseline: 727 entries recoverable; five changed originals preserved.')

def counts(rows):
    return {'correct':sum(r['prediction']==r['actual'] for r in rows),'wrong':sum(r['prediction'] is not None and r['prediction']!=r['actual'] for r in rows),'abstain':sum(r['prediction'] is None for r in rows)}

def verify_campaign(name,protocol,replay):
    path=R/(name+'.json');d=json.loads(path.read_bytes());spec=protocol[name];require(sha(path)==spec['sha256'],'campaign bytes '+name);require((d['seed'],d['trials'],d['queries'],d['held'])==(spec['seed'],spec['trials'],spec['queries'],spec['held']),'campaign protocol '+name)
    require(len(d['runs'])==d['trials']*len(FAMILIES),'world count');seen=set();total=0;by_arm={}
    for run in d['runs']:
        k=(run['seed'],run['law']);require(k not in seen,'duplicate world');seen.add(k);w=World(run['seed']);ref=None
        for arm,record in run['arms'].items():
            result=record['result'];rows=result['rows'];require(len(rows)==d['held'],'heldout count');inputs=[r['input'] for r in rows]
            if ref is None:ref=inputs
            require(inputs==ref,'arms differ in heldout cases');require(all(r['actual']==w.observe(r['input'],run['law']) for r in rows),'reference outcome discrepancy');c=counts(rows);require(all(c[k]==result[k] for k in c),'score discrepancy');by_arm.setdefault(arm,[]).append(c);total+=len(rows)
    for arm,records in by_arm.items():require(all(d['summary'][arm][k]==sum(r[k] for r in records) for k in ('correct','wrong','abstain')),'summary discrepancy')
    if replay:require(canonical(d)==canonical(campaign(d['seed'],d['trials'],d['queries'],d['held'])),'campaign deterministic replay mismatch')
    print(f'{name}: {len(seen)} worlds; {total} scored arm predictions verified'+('; exact replay' if replay else ''))
    return seen

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--replay',action='store_true');a=p.parse_args();baseline();protocol=json.loads((R/'protocol.json').read_bytes())
    for n,h in protocol['source_sha256'].items():
        if n=='ix_zero/continuous_semantics.py':
            # The original source is recoverable exactly by reversing the
            # portable summation fix; the frozen protocol remains unchanged.
            fixed=(ROOT/n).read_bytes()
            imp=b'from math import fsum\n'
            call=b'score+=1-fsum((v/n)**2 for v in ct.values())'
            require(fixed.count(imp)==1 and fixed.count(call)==1,'portable summation fix missing or ambiguous')
            original=fixed.replace(imp,b'',1).replace(call,b'score+=1-sum((v/n)**2 for v in ct.values())',1)
            require(hashlib.sha256(original).hexdigest()==h,'frozen source reconstruction '+n)
        else:require(sha(ROOT/n)==h,'frozen source '+n)
    x=verify_campaign('primary',protocol,a.replay);y=verify_campaign('confirmation',protocol,a.replay);require(not x&y,'campaign overlap')
    path=R/'original_world.json';require(sha(path)==protocol['original_world_sha256'],'historical fixture result hash');d=json.loads(path.read_bytes());require(canonical(d)==canonical(world_replay()),'historical fixture exact replay mismatch');print('Original Unfamiliar World: exact deterministic replay, including same-name revision and plans.')
    print('Evidence integrity verified; authored fixtures do not certify AGI or independent real-world observer provenance.')
if __name__=='__main__':main()

"""Read-only verification of v7 benchmark evidence and preserved v6 files."""
import hashlib
import json
from pathlib import Path
import random
import tarfile
import zipfile
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'results'
CHANGED={'README.md','NOTICE.md','LICENSE-COMPONENTS.md','pyproject.toml',
         'ix_zero/__init__.py','ix_zero/cli.py','ix_zero/external_eval.py',
         'ix_zero/research_workspace.py','ix_zero/structural.py',
         'docs/RELEASE_VALIDATION.md','results/README.md','.github/workflows/ci.yml'}

def require(condition, message):
    if not condition:raise ValueError(message)

def sha(data):return hashlib.sha256(data).hexdigest()
def read(path):return json.loads(path.read_bytes())
def manifest(data):return {line[66:]:line[:64] for line in data.decode().splitlines()}
def without_time(row):return {k:v for k,v in row.items() if k!='seconds'}

def main():
    base=R/'v7_baseline'; prov=read(base/'provenance.json'); raw=(base/'MANIFEST-v6.0.0.sha256').read_bytes(); old=manifest(raw)
    require(len(old)==553 and sha(raw)==prov['baseline_manifest_sha256'],'baseline manifest')
    for n,h in old.items():
        if n not in CHANGED:require(sha((ROOT/n).read_bytes())==h,'historical file changed: '+n)
    require(sha((base/'README-v6.0.0.md').read_bytes())==old['README.md'],'historical README')
    require(sha((ROOT/'docs/RELEASE_VALIDATION_V6_STRUCTURAL.md').read_bytes())==old['docs/RELEASE_VALIDATION.md'],'historical validation')
    prior=R/'v7_prior_research/IX-Zero-Next-Version-Cognitive-Research.zip'
    require(sha(prior.read_bytes())==prov['prior_research_archive_sha256'],'prior archive')
    with zipfile.ZipFile(prior) as z:
        m=next(n for n in z.namelist() if n.endswith('/RESEARCH-MANIFEST.sha256')); nested=manifest(z.read(m)); prefix=m.rsplit('/',1)[0]+'/'
        require(len(nested)==29,'prior inventory')
        for n,h in nested.items():require(sha(z.read(prefix+n))==h,'prior file: '+n)
    print('Historical preservation and prior research archive: verified')
    ext=R/'v7_external'; reviewer=ext/'reviewer'; local=ext/'local'
    for n,h in manifest((reviewer/'SHA256SUMS').read_bytes()).items():require(sha((reviewer/n).read_bytes())==h,'reviewer package: '+n)
    data={}
    with tarfile.open(reviewer/'ARC-AGI-master-399030444e0a.tar.gz','r:gz') as t:
        require(t.pax_headers.get('comment')=='399030444e0ab0cc8b4e199870fb20b863846f34','dataset revision')
        for member in t:
            p=member.name.split('/')
            if member.isfile() and len(p)==4 and p[1]=='data' and p[2] in ('training','evaluation') and p[3].endswith('.json'):
                data[(p[2],p[3][:-5])]=t.extractfile(member).read()
    require(Counter(k[0] for k in data)=={'training':400,'evaluation':400},'dataset inventory')
    runs=[(reviewer/'arc-external.json',reviewer/'arc-selection.json','training',False),(local/'replay.json',local/'replay-selection.json','training',False),(local/'eval.json',local/'eval-selection.json','evaluation',False),(local/'portfolio.json',local/'portfolio-selection.json','evaluation',True)]
    reports=[]; rows_checked=0
    for report,selection,split,new in runs:
        d=read(report); s=read(selection); require(d['selection']==s,'selection record: '+report.name)
        require(len(s['source_hashes'])>=124,'source inventory')
        for n,h in s['source_hashes'].items():require((sha((ROOT/n).read_bytes()) if new else old[n])==h,'frozen source: '+n)
        eligible=sorted(i for part,i in data if part==split and i not in s['excluded']);require(eligible==s['eligible_ids'] and random.Random(s['seed']).sample(eligible,s['count'])==s['ids'],'seeded selection')
        grants=s['candidate_grants'] if new else dict.fromkeys(('enumerator','objects','relational'),s['candidate_cap_per_solver'])
        require(Counter((r['id'],r['solver']) for r in d['rows'])==Counter((i,a) for i in s['ids'] for a in grants),'row inventory')
        for r in d['rows']:
            blob=data[(split,r['id'])]; y=[v['output'] for v in json.loads(blob)['test']]; p=r['predictions']
            require(sha(blob)==r['task_sha256'] and y==r['expected'] and len(y)==len(p),'task evidence')
            c=sum(a==b for a,b in zip(p,y)); abst=p.count(None); wrong=len(y)-c-abst
            require((c,wrong,abst,c==len(y))==(r['correct'],r['wrong'],r['abstentions'],r['exact_task']),'row scoring')
            require(0<=r['attempted']<=grants[r['solver']],'candidate grant');rows_checked+=1
        for a in grants:
            rr=[r for r in d['rows'] if r['solver']==a]; summary=d['summary'][a]
            for k in ('correct','wrong','abstentions','attempted','exact_task'):
                out={'exact_task':'exact_tasks','correct':'correct' if new else 'correct_pairs','wrong':'wrong' if new else 'wrong_pairs'}.get(k,k)
                require(sum(r[k] for r in rr)==summary[out],'summary scoring')
            require(sum(r['error'] is not None for r in rr)==summary['errors'],'error count')
        reports.append(d)
    require([without_time(r) for r in reports[0]['rows']]==[without_time(r) for r in reports[1]['rows']],'reviewer replay')
    portfolio=reports[-1]['selection']; excluded=set(portfolio['excluded'])
    for s in (reports[0]['selection'],reports[2]['selection'],read(local/'aborted-portfolio-selection.json')):require(set(s['ids'])<=excluded,'previous exposure exclusion')
    print(f'ARC: {rows_checked} rows scored and verified; original replay agrees excluding runtime')
    count=0
    for seed in (731001,732001):
        a=read(R/f'v7_adaptive/adaptive-{seed}.json');b=read(R/f'v7_adaptive/v6-{seed}.json');require(len(a['cases'])==len(b['cases'])==52,'paired cases')
        for x,y in zip(a['cases'],b['cases']):
            for k in ('family','seed','train','audit'):require(x[k]==y[k],'paired development/audit')
            require([(r['input'],r['expected']) for r in x['held']]==[(r['input'],r['expected']) for r in y['held']],'paired test')
            for c in (x,y):
                inputs=[json.dumps(v[0]) for v in c['train']+c['audit']]+[json.dumps(v['input']) for v in c['held']]
                require(len(inputs)==len(set(inputs))==40,'partition isolation')
                tally=Counter()
                for h in c['held']:
                    outcome='abstain' if h['prediction'] is None else 'correct' if h['prediction']==h['expected'] else 'wrong'
                    require(h['outcome']==outcome,'held scoring');tally[outcome]+=1;count+=1
                require(all(tally[k]==c[k] for k in ('correct','wrong','abstain')),'case scoring')
            require(x['candidate_input_evaluations']<=a['grant'] and y['candidate_input_evaluations']<=b['grant'],'synthetic grant')
        for d in (a,b):
            for f,s in d['summary'].items():
                for k in ('correct','wrong','abstain','candidate_input_evaluations'):require(s[k]==sum(c[k] for c in d['cases'] if c['family']==f),'campaign summary')
    print(f'Authored campaigns: {count} scored arm predictions verified')
    print('Evidence verification passed (record integrity, not proof of general intelligence).')

if __name__=='__main__':main()

"""Independent exhaustive support audit of the Stage 5 campaign's issued answers."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import gzip,json
from pathlib import Path


def audit(data):
    records=[];totals=Counter()
    for r in data['runs']:
        e=r['evidence'];ch=e['embodiment']['channels'];n=len(e['embodiment']['actions'])*len(e['embodiment']['contexts']);point=r['holdout'];receipts=[q for q in e['organization']['receipts'] if q['calibrated'] and not q['denied']]
        if not receipts:continue
        def fits(pair):
            return all(sum(pair[ch.index(t)][q['probe']['point']] for t in q['probe']['tasks'])%2==q['value'] for q in receipts)
        bank=tuple(product((0,1),repeat=n));shadow=[(a,b) for a,b in product(bank,repeat=2) if fits((a,b))]
        for i,p in enumerate(r['predictions']):
            v=p['views']['integrated'];value=v['value']
            if value is None:continue
            witness=next((s for s in shadow if s[i][point]!=value),None)
            status='countermodel_survives' if witness else 'entailed_within_binary_contract' if shadow else 'contradictory_constraints'
            records.append({'seed':r['seed'],'family':r['family'],'arm':r['arm'],'channel':p['channel'],'point':point,'issued':value,'scored':v['status'],
                            'support':status,'unrestricted_assignments':len(shadow),'witness':witness})
            totals[(status,v['status'])]+=1
    return {'records':records,'totals':[{'support':s,'scored':v,'count':n} for (s,v),n in sorted(totals.items())],
            'scope':'All total binary tables in the declared finite domain; actual calibrated receipts only; no claim of source truth.'}


def main():
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    raw=gzip.decompress(a.path.read_bytes()) if a.path.suffix=='.gz' else a.path.read_bytes();d=json.loads(raw);r=audit(d)
    r['campaign_sha256']=sha256(raw).hexdigest();a.out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8');print(json.dumps(r['totals'],sort_keys=True))

if __name__=='__main__':main()

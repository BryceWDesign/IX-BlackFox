"""M4: finite reciprocal repair using a descendant as a constraint, not an oracle.

Static binary ports only. Candidate evaluation is offline against actual logged
readings and separate host references. No target labels, source rewriting, or
unannounced authority. All viable maps are retained; a unique candidate in a
restricted edit language is not proof of correctness outside that language.
"""
from copy import deepcopy
from itertools import product, permutations
from .capability_v10 import digest
from .cumulative_v10 import Trace, frozen, fit_raw_tree, raw_features, tool_record, validate_bank
from .instrument_v10 import bit

INPUTS=tuple(product((0,1),repeat=3))
MAPS=tuple(product((0,1),repeat=8))


def truth(tool,bank):
    validate_bank(bank)
    if tool not in bank or bank[tool]['arity']!=1:raise ValueError('unary tool required')
    return tuple(Trace('offline-map',1,lambda i,j:r[j],bank).call(tool,(0,)) for r in INPUTS)


def local_maps(old):
    if len(old)!=8 or any(not bit(x) for x in old):raise ValueError('invalid old map')
    return tuple(sorted({tuple(old[INPUTS.index(tuple(r[j] for j in p))]^flip for r in INPUTS)
                         for p in permutations(range(3)) for flip in (0,1)}))


def relation_table(tool,bank,ancestor):
    """Compile the actually acquired binary descendant, not a supplied XOR rule."""
    validate_bank(bank)
    if ancestor not in bank or tool not in bank:raise ValueError('missing tool')
    p=bank[tool]['program']
    if bank[tool]['arity']!=2 or p['kind']!='table':raise ValueError('relation scope')
    fs=frozen(p['features']);rows=dict(frozen(p['rows']))
    if len(fs)!=2 or set(fs)!={('call',ancestor,(0,)),('call',ancestor,(1,))}:raise ValueError('not an independent-slot descendant')
    table=tuple(rows.get(tuple(x[f[2][0]] for f in fs)) for x in product((0,1),repeat=2))
    if any(not bit(v) for v in table):raise ValueError('incomplete relation')
    return table


def measure(episode,n,callback,reference,*,static=True,budget=None):
    """Collect a finite row, with a separate, host-granted reference receipt.

    No repeat reads or reset assumption for unknown/dynamic scope: refuse that
    contract before taking actions. A denied port is charged and not imputed.
    """
    if type(static) is not bool or not callable(callback) or not callable(reference):raise ValueError('measurement grant')
    if not static: return {'episode':episode,'status':'unsupported_dynamic_scope','trace':None,'reference':None,'readings':None}
    tr=Trace(episode,n,callback,{},budget=budget)
    values=tuple(tr.probe(i,j) for i in range(n) for j in range(3))
    snapshot=tr.snapshot();v=reference()
    if v is not None and not bit(v):raise ValueError('reference value')
    ref={'episode':episode,'source':'host_reference','value':v,'trace':digest(snapshot)}
    return {'episode':episode,'status':'complete' if all(bit(x) for x in values) and bit(v) else 'incomplete',
            'trace':snapshot,'reference':dict(ref,digest=digest(ref)),
            'readings':tuple(tuple(values[i*3:i*3+3]) for i in range(n))}


def constraints(rows):
    """Verify receipt chains and reference binding before using any row."""
    if not isinstance(rows,(tuple,list)) or len(rows)>128:raise ValueError('measurement inventory')
    seen=set();out=[]
    for row in rows:
        ep=row['episode']
        if ep in seen:raise ValueError('duplicate episode')
        seen.add(ep)
        if row['status']=='unsupported_dynamic_scope':
            if any(row[k] is not None for k in ('trace','reference','readings')):raise ValueError('dynamic scope')
            continue
        tr=row['trace'];ref=row['reference'];rr=row['readings'];n=len(rr)
        raw_features(n)
        if tr['episode']!=ep or tr['calls'] or tr['feature_requests'] or type(tr['budget']) is not int or not 0<=len(tr['receipts'])<=tr['budget']<=3*n:raise ValueError('trace scope')
        previous='0'*64;actual=[None]*(3*n);halt=False
        for i,r in enumerate(tr['receipts']):
            obj={k:v for k,v in r.items() if k!='digest'}
            if halt or set(r)!={'episode','seq','slot','port','value','previous','digest'} or any(type(r[k]) is not int for k in ('seq','slot','port')) or r['episode']!=ep or r['seq']!=i or r['slot']!=i//3 or r['port']!=i%3 or r['previous']!=previous or digest(obj)!=r['digest'] or (r['value'] is not None and not bit(r['value'])):raise ValueError('receipt chain')
            actual[i]=r['value'];halt=r['value'] is None;previous=r['digest']
        if frozen(rr)!=tuple(tuple(actual[i*3:i*3+3]) for i in range(n)):raise ValueError('raw values')
        if ref['episode']!=ep or ref['source']!='host_reference' or ref['trace']!=digest(tr) or digest({k:v for k,v in ref.items() if k!='digest'})!=ref['digest'] or (ref['value'] is not None and not bit(ref['value'])):raise ValueError('reference binding')
        complete=all(bit(x) for x in actual) and bit(ref['value'])
        if row['status']!=('complete' if complete else 'incomplete'):raise ValueError('row status')
        if complete:out.append((tuple(INPUTS.index(tuple(r)) for r in rr),ref['value']))
    return tuple(out)


def evaluate_constraint(mapping,rule,entry):
    inds,y=entry
    if len(inds)==1:return mapping[inds[0]]==y
    if len(inds)==2 and rule is not None:return rule[2*mapping[inds[0]]+mapping[inds[1]]]==y
    raise ValueError('unsupported reference arity')


def repair(old,rows,rule=None,*,language='local',order=None,limit=None):
    if language not in ('local','full'):raise ValueError('language')
    local=local_maps(old);bank=local if language=='local' else MAPS
    if rule is not None and (len(rule)!=4 or any(not bit(v) for v in rule)):raise ValueError('relation map')
    cs=constraints(rows)
    if any(len(c[0]) not in (1,2) for c in cs):raise ValueError('reference arity')
    cs=tuple(c for c in cs if len(c[0])==1 or rule is not None)
    contradiction=any(not evaluate_constraint(old,rule,c) for c in cs)
    if order is not None:
        order=tuple(tuple(x) for x in order)
        if len(order)!=len(bank) or set(order)!=set(bank):raise ValueError('ranking must be a permutation')
        bank=order
    if limit is None:limit=len(bank)
    if type(limit) is not int or not 0<=limit<=len(bank):raise ValueError('search budget')
    viable=[];checks=0
    for m in bank[:limit]:
        ok=True
        for c in cs:
            checks+=1
            if not evaluate_constraint(m,rule,c):ok=False;break
        if ok:viable.append(m)
    complete=limit==len(bank)
    candidate=viable[0] if complete and len(viable)==1 else None
    # Truncated search cannot imply uniqueness. Proposals are only eligible
    # for separate validation, and only after a complete scoped search.
    return {'language':language,'contradiction':contradiction,'constraints':len(cs),'viable':tuple(sorted(viable)),
            'candidate':candidate,'first_consistent':viable[0] if viable else None,'complete':complete,
            'work':{'candidates':limit,'constraint_checks':checks,'unsearched':len(bank)-limit},'authorization':False}


def program(mapping):
    if len(mapping)!=8 or any(not bit(v) for v in mapping):raise ValueError('map')
    p,w=fit_raw_tree(INPUTS,mapping,raw_features(1))
    if p is None:raise ValueError('unexpressible map')
    return p,w


def rebind(bank,old,new,validation_digest):
    """Content-addressed replacement. Return new bank, old→new lineage.

    This does not establish validity: callers must validate all affected
    descendants on independent references before committing the returned bank.
    """
    validate_bank(bank);validate_bank({new['identity']:new})
    if old not in bank or bank[old]['arity']!=new['arity'] or (new['identity'] in bank and new['identity']!=old):raise ValueError('replacement scope')
    updated={new['identity']:deepcopy(new)};ids={old:new['identity']};pending=set(bank)-{old}
    while pending:
        progress=False
        for key in sorted(pending):
            t=bank[key];p=deepcopy(t['program']);deps={f[1] for f in p.get('features',()) if f[0]=='call'}
            if not deps<=set(ids):continue
            if any(ids[k]!=k for k in deps):
                p['features']=tuple(('call',ids[f[1]],tuple(f[2])) if f[0]=='call' else tuple(f) for f in p['features'])
                t=tool_record(t['arity'],p,digest({'parent':key,'dependencies':sorted((d,ids[d]) for d in deps)}),validation_digest)
            ids[key]=t['identity'];updated[t['identity']]=deepcopy(t);pending.remove(key);progress=True
        if not progress:raise ValueError('dependency order')
    validate_bank(updated);return updated,ids


def validate_candidate(mapping,rows):
    cs=constraints(rows)
    if any(len(c[0])!=1 for c in cs):raise ValueError('direct validation required')
    return {'correct':sum(mapping[i[0]]==y for i,y in cs),'wrong':sum(mapping[i[0]]!=y for i,y in cs),'missing':len(rows)-len(cs)}

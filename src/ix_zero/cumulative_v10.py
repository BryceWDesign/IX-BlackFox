"""M3: bounded composition of acquired evidence-producing instruments.

A closed interpreter over binary observation ports, M2 trees and learned finite
truth tables. No source execution, external inference, new authority, or target
labels. Tools are immutable content-addressed data. Static-world reads may be
cached *within* an episode; this is not valid for arbitrary changing sensors.
"""
from copy import deepcopy
from itertools import combinations, permutations
from functools import lru_cache
from .capability_v10 import digest
from .instrument_v10 import validate_tool, restore_tool, bit

MAX_SLOTS=3
MAX_TOOLS=12
MAX_FEATURES=64


def frozen(x):
    if isinstance(x,list): return tuple(frozen(y) for y in x)
    if isinstance(x,tuple): return tuple(frozen(y) for y in x)
    return x


def raw_features(n):
    if type(n) is not int or not 1<=n<=MAX_SLOTS: raise ValueError('slot scope')
    return tuple(('raw',i,j) for i in range(n) for j in range(3))


def features(n,bank):
    out=list(raw_features(n))
    for key,t in sorted(bank.items()):
        if t['arity']<=n:
            out.extend(('call',key,p) for p in permutations(range(n),t['arity']))
    if len(out)>MAX_FEATURES: raise ValueError('feature cap')
    return tuple(out)


def tool_record(arity, program, source, validation):
    obj={'arity':arity,'program':program,'source':source,'validation':validation}
    return dict(obj,identity=digest(obj))


def validate_bank(bank):
    if type(bank) is not dict or len(bank)>MAX_TOOLS: raise ValueError('bank cap')
    visiting=set();done=set()
    def visit(key):
        if key in visiting: raise ValueError('cycle')
        if key in done:return
        if key not in bank: raise ValueError('missing dependency')
        t=bank[key]
        if set(t)!={'arity','program','source','validation','identity'} or key!=t['identity'] or digest({k:v for k,v in t.items() if k!='identity'})!=key:
            raise ValueError('tool identity')
        raw_features(t['arity'])
        for k in ('source','validation'):
            v=t[k]
            if type(v) is not str or len(v)!=64 or any(c not in '0123456789abcdef' for c in v):raise ValueError('lineage')
        visiting.add(key);p=t['program']
        if p['kind']=='tree':
            if set(p)!={'kind','instrument'} or t['arity']!=1:raise ValueError('tree scope')
            ins=restore_tool(p['instrument']);validate_tool(ins)
            if not ins['admitted'] or len(ins['actions'])!=3:raise ValueError('unadmitted instrument')
        elif p['kind']=='table':
            if set(p)!={'kind','features','rows'}:raise ValueError('table shape')
            fs=frozen(p['features']);rows=frozen(p['rows'])
            if not 1<=len(fs)<=9 or len(set(fs))!=len(fs) or len(rows)>512:raise ValueError('table limits')
            seen=set()
            for inp,v in rows:
                if len(inp)!=len(fs) or any(not bit(x) for x in inp) or not bit(v) or inp in seen:raise ValueError('table row')
                seen.add(inp)
            if not seen:raise ValueError('empty table')
            for f in fs:
                if f[0]=='raw' and f in raw_features(t['arity']):continue
                if len(f)!=3 or f[0]!='call':raise ValueError('feature')
                visit(f[1]);mapping=f[2]
                if len(mapping)!=bank[f[1]]['arity'] or len(set(mapping))!=len(mapping) or any(type(i) is not int or not 0<=i<t['arity'] for i in mapping):raise ValueError('call scope')
        elif p['kind']=='raw_tree':
            if set(p)!={'kind','tree'}:raise ValueError('raw tree shape')
            def check(q,seen):
                if len(q)==2 and q[0]=='emit' and bit(q[1]):return
                if len(q)!=4 or q[0]!='probe' or q[1] not in raw_features(t['arity']) or q[1] in seen:raise ValueError('raw tree scope')
                check(q[2],seen|{q[1]});check(q[3],seen|{q[1]})
            check(frozen(p['tree']),set())
        else:raise ValueError('unknown program')
        visiting.remove(key);done.add(key)
    for key in bank:visit(key)
    return bank


class Trace:
    """Episode-local recorder; host callback alone reads the environment."""
    def __init__(self, episode,n,callback,bank,*,sham=(),budget=None):
        raw_features(n);bank=deepcopy(bank);validate_bank(bank)
        if not callable(callback) or not isinstance(episode,str) or not episode:raise ValueError('episode')
        if not set(sham)<=set(bank):raise ValueError('unknown sham')
        self.episode=episode;self.n=n;self.callback=callback;self.bank=bank;self.sham=frozenset(sham)
        self.budget=3*n if budget is None else budget
        if type(self.budget) is not int or not 0<=self.budget<=3*n:raise ValueError('budget')
        self.receipts=[];self.calls=[];self.cache={};self.tool_cache={};self.halted=False;self.feature_requests=0;self.closed=False
    def probe(self,i,j):
        if self.closed or type(i) is not int or type(j) is not int or ('raw',i,j) not in raw_features(self.n):raise ValueError('probe scope')
        if self.halted:return None
        if (i,j) in self.cache:return self.cache[i,j]
        if len(self.receipts)>=self.budget:return None
        v=self.callback(i,j)
        if v is not None and not bit(v):raise ValueError('nonbinary reading')
        row={'episode':self.episode,'seq':len(self.receipts),'slot':i,'port':j,'value':v,'previous':self.receipts[-1]['digest'] if self.receipts else '0'*64}
        self.receipts.append(dict(row,digest=digest(row)));self.cache[i,j]=v
        if v is None:self.halted=True
        return v
    def feature(self,f,slots=None):
        self.feature_requests+=1
        slots=tuple(range(self.n)) if slots is None else slots
        f=frozen(f)
        if type(f) is not tuple or len(f)!=3 or not slots or len(set(slots))!=len(slots) or any(type(i) is not int or not 0<=i<self.n for i in slots):raise ValueError('feature scope')
        if f[0]=='raw' and type(f[1]) is int and 0<=f[1]<len(slots):return self.probe(slots[f[1]],f[2])
        if f[0]=='call' and type(f[2]) is tuple and all(type(i) is int and 0<=i<len(slots) for i in f[2]):return self.call(f[1],tuple(slots[i] for i in f[2]))
        raise ValueError('feature')
    def call(self,key,slots):
        if self.closed:raise ValueError('closed episode')
        if key not in self.bank:return None
        t=self.bank[key]
        if len(slots)!=t['arity'] or len(set(slots))!=len(slots) or any(type(i) is not int or not 0<=i<self.n for i in slots):raise ValueError('call slots')
        if self.halted:return None
        cachekey=(key,slots)
        if cachekey in self.tool_cache:return self.tool_cache[cachekey]
        start=len(self.receipts);p=t['program']
        if p['kind']=='tree':
            ins=restore_tool(p['instrument']);q=ins['program']
            while q[0]=='probe':
                v=self.probe(slots[0],ins['actions'].index(q[1]))
                if v is None:break
                q=q[2+v]
            out=q[1] if q[0]=='emit' else None
        else:out=self.evaluate(p,slots)
        # Sham executes exactly the same underlying procedure; only its
        # exposed bit is replaced. It cannot add authority or be admitted.
        original=out
        if key in self.sham and out is not None:out=0
        self.calls.append({'tool':key,'slots':slots,'start':start,'end':len(self.receipts),'original':original,'value':out,'sham':key in self.sham})
        self.tool_cache[cachekey]=out
        return out
    def evaluate(self,p,slots=None):
        if p['kind']=='raw_tree':
            q=frozen(p['tree'])
            while q[0]=='probe':
                v=self.feature(q[1],slots)
                if v is None:return None
                q=q[2+v]
            return q[1]
        if p['kind']!='table':raise ValueError('table expected')
        values=tuple(self.feature(f,slots) for f in p['features'])
        if any(v is None for v in values):return None
        return dict((tuple(k),v) for k,v in p['rows']).get(values)
    def snapshot(self):
        self.closed=True
        return {'episode':self.episode,'receipts':deepcopy(self.receipts),'calls':deepcopy(self.calls),'feature_requests':self.feature_requests,'budget':self.budget}


def fit(matrix,labels,fs,*,width=2,full_raw=False):
    """Fit exact partial Boolean tables, minimizing feature count then cost proxy.

    Training labels must be host references. Feature values are conditional
    readings (including derived ones), never asserted as independent truth.
    Incomplete or conflicting candidate tables cannot be admitted. Search
    is bounded, no use of validation labels for ranking or alternate retry.
    """
    fs=tuple(frozen(f) for f in fs)
    if not matrix or len(matrix)!=len(labels) or len(fs)>MAX_FEATURES or len(set(fs))!=len(fs) or any(len(row)!=len(fs) or any(v is not None and not bit(v) for v in row) for row in matrix) or any(not bit(v) for v in labels):raise ValueError('fit data')
    if width not in (1,2):raise ValueError('width')
    if full_raw:
        sets=(tuple(i for i,f in enumerate(fs) if f[0]=='raw'),)
    else:sets=(inds for k in range(1,width+1) for inds in combinations(range(len(fs)),k))
    work={'candidates':0,'row_checks':0};best=None
    for inds in sets:
        if not inds:continue
        work['candidates']+=1;table={};ok=True
        for row,y in zip(matrix,labels):
            work['row_checks']+=1;key=tuple(row[i] for i in inds)
            if any(v is None for v in key) or (key in table and table[key]!=y):ok=False;break
            table[key]=y
        if not ok:continue
        chosen=tuple(fs[i] for i in inds)
        # Raw features are preferred on ties; no special treatment of the
        # evaluator's desired A/B/C decomposition.
        rank=(len(inds),sum(f[0]=='call' for f in chosen),repr(chosen))
        p={'kind':'table','features':chosen,'rows':tuple(sorted(table.items()))}
        if best is None or rank<best[0]:best=(rank,p)
    return (None if best is None else best[1]),work


def fit_raw_tree(matrix,labels,fs,*,allow_missing=False):
    """Exact raw-only binary decision tree, optimized total source probes.

    Dynamic programming over partial observation states. Full raw calibration
    is required by the complete campaign; sparse mode only splits where every
    reachable row actually contains the relevant reading. No missing values
    are imputed. No calls to learned tools. This is a stronger
    conventional learner than a width-two feature table. Work counters are
    not interchangeable with table row checks or measured CPU time.
    """
    fs=tuple(frozen(f) for f in fs);inds=tuple(i for i,f in enumerate(fs) if f[0]=='raw')
    if not matrix or len(matrix)!=len(labels) or not 1<=len(inds)<=9 or any(len(r)!=len(fs) for r in matrix) or any(not bit(v) for v in labels) or any(not bit(r[i]) and not (allow_missing and r[i] is None) for r in matrix for i in inds):raise ValueError('raw tree data')
    work={'candidates':0,'row_checks':0,'dp_states':0}
    @lru_cache(None)
    def solve(rows,remaining):
        work['dp_states']+=1;work['row_checks']+=len(rows)
        ys={labels[r] for r in rows}
        if len(ys)==1:return (0,1,('emit',next(iter(ys))))
        if not remaining:return None
        best=None
        for i in remaining:
            work['candidates']+=1;work['row_checks']+=len(rows)
            if any(matrix[r][i] is None for r in rows):continue
            branches=tuple(tuple(r for r in rows if matrix[r][i]==v) for v in (0,1))
            if not all(branches):continue
            nxt=tuple(j for j in remaining if j!=i)
            a,b=(solve(branch,nxt) for branch in branches)
            if a is None or b is None:continue
            row=(len(rows)+a[0]+b[0],1+a[1]+b[1],('probe',fs[i],a[2],b[2]))
            if best is None or (row[0],row[1],repr(row[2]))<(best[0],best[1],repr(best[2])):best=row
        return best
    r=solve(tuple(range(len(labels))),inds)
    return (None if r is None else {'kind':'raw_tree','tree':r[2]}),work

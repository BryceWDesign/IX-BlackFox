"""Bounded integrated cognitive-development session, version 9.0.0.

The host owns all measurements, grants, contexts and source declarations.
No model output is an observation; no inferred permission or executable
learning. The stages share real observation receipts, not votes. Unified readout preserves the union of total binary behavior classes across
finite model families, then filters only by acquired calibrated constraints.
Agreement is conditional on the bounded language and host assumptions.
"""
from dataclasses import asdict
from itertools import product
from .cognitive_v9 import CognitiveInquiry, Source, WorkLimit
from .embodiment_v9 import EmbodimentInquiry
from .organization_v9 import OrganizedInquiry, Probe, import_embodiment, POLICIES
from .continual_v9 import EpisodicStore, probe_features, select_method, evaluate_method
from . import structural as st


class IntegratedInquiry:
    """One static, resettable sandbox episode. Explicit host calls only.

    Direct measurement grants are separate from parity grants. A direct vector
    costs one host trial, whereas its per-channel receipts are derived views
    of that same trial (not additional independent samples). The host can
    decline any proposal. A new context or changed encoding requires a new
    episode; old memories are candidate terms only.
    """
    def __init__(self, actions, contexts, channels, direct, relational, source,
                 *, memory=None, memory_context='episode', method=('feature',0),
                 depth=2, seed=0, curriculum='joint', recall=True, relation_policy='union'):
        if type(source) is not Source or type(recall) is not bool:
            raise ValueError('explicit source and recall policy required')
        evaluate_method(method,(0,0,0,0))
        if relation_policy not in (*POLICIES,'union'): raise ValueError('invalid relation policy')
        self.source=source
        self.embodiment=EmbodimentInquiry(actions,contexts,channels,direct,source,budget=len(direct),policy=curriculum,seed=seed)
        e=self.embodiment
        if (len(e.actions),len(e.contexts)) not in ((2,2),(2,3),(3,2)) or len(e.channels)!=2 or len(e.legal)<3:
            raise ValueError('integration supports two channels and at least three direct points')
        self.domain=tuple((e.actions.index(a),e.contexts.index(c)) for a,c in e.domain)
        self.direct=tuple(self.encode(p) for p in e.legal)
        self.relations=tuple(dict.fromkeys(relational))
        if any(type(i) is not int or not 0<=i<len(self.domain) for i in self.relations):
            raise ValueError('invalid relation grant')
        if type(depth) is not int or not 1<=depth<=3:
            raise ValueError('bounded reconstruction depth required')
        self.depth=depth; self.method=method;self.recall=recall
        self.memory=EpisodicStore() if memory is None else memory
        if type(self.memory) is not EpisodicStore: raise ValueError('invalid memory store')
        if type(memory_context) is not str or not 1<=len(memory_context)<=60: raise ValueError('invalid context')
        self.memory_context=memory_context
        self.relation_policy=relation_policy;self.seed=seed
        self.stage='warm';self.reflective={};self.cognitive={};self.retrieval={};self.references={}
        self.organization=None;self.pending=None;self.events=[];self.audits={};self.retained={};self.memory_errors={};self.work={'feature':0,'ranking':0,'retrieval':0,'scalar_build':0,'retention_checks':0,'union_checks':0}
        self.bridge=[];self._joint_cache=None

    def encode(self,p):
        return self.embodiment.actions.index(p[0]),self.embodiment.contexts.index(p[1])

    def decode(self,x):
        return self.embodiment.actions[x[0]],self.embodiment.contexts[x[1]]

    def choose_warm(self):
        if self.stage!='warm' or self.pending is not None: raise ValueError('warm stage or pending receipt')
        p=self.embodiment.choose()
        if p is not None: self.pending=('vector',p)
        return p

    def _new_cognitive(self,channel,refs=()):
        """Replay direct receipts, never relational predictions or remembered labels."""
        a=CognitiveInquiry(self.domain,(self.source,),wide=False,references=refs,probe_pool=self.direct)
        k=self.embodiment.channels.index(channel)
        for r in self.embodiment.receipts:
            x=self.encode(r.pair)
            a.observe(self.source.name,x,None if r.denied else r.value[k],denied=r.denied)
        self.work['scalar_build']+=a.work
        return a

    def build(self):
        """Challenge each representation and retrieve compatible memory proposals."""
        if self.stage!='warm' or self.pending is not None or not self.embodiment.receipts:
            raise ValueError('warm receipts required')
        e=self.embodiment
        for c in e.channels:
            a=self._new_cognitive(c)
            if self.recall:
                choice=self.memory.select(a,work=100000)
                self.retrieval[c]={k:v for k,v in choice.items() if k!='references'}
                self.work['retrieval']+=choice['work']
                if choice['references']: a=self._new_cognitive(c,choice['references'])
            self.cognitive[c]=a
            if e.rows and not e.conflicts:
                self.reflective[c]=e.reflective_channel(c,depth=self.depth)
        self.stage='reflective'

    def choose_direct(self):
        """Stage 4 learned/fixed scoring expression ranks legal unseen inputs.

        Each channel offers a separate ranking. The first channel in the host
        order with usable features proposes a point. This simple scheduling
        rule is authored and is compared with fixed methods in the experiment.
        """
        if self.stage not in ('reflective','validation') or self.pending is not None:
            raise ValueError('not ready for direct proposal')
        e=self.embodiment;seen={r.pair for r in e.receipts}
        options=[p for p in e.legal if p not in seen]
        if not options:return None
        p=None;chosen_channel=None
        for c,a in self.cognitive.items():
            f,w=probe_features(a,self.source.name);self.work['feature']+=w
            f=tuple((x,v) for x,v in f if self.decode(x) in options)
            if f:
                x,w=select_method(f,self.method);self.work['ranking']+=w
                p=self.decode(x);chosen_channel=c;break
        if p is None:p=options[0]
        x=self.encode(p)
        frozen=[]
        # The audit is precommitted before the host supplies the observation.
        if self.source.calibrated:
            for c,a in self.cognitive.items():
                try:
                    if a.forecast(x)['status']=='conditional_agreement':
                        a.freeze((x,));frozen.append(c)
                except (ValueError,WorkLimit):pass
            for c,a in self.reflective.items():
                try:a.freeze((x,))
                except ValueError:pass
        self.audits={'cognitive':tuple(frozen),'input':x}
        self.pending=('vector',p)
        self.events.append({'kind':'direct_proposal','phase':self.stage,'pair':p,'channel':chosen_channel,'frozen':frozen})
        return p

    def observe_vector(self,p,value=None,*,denied=False):
        p=tuple(p)
        if self.pending!=('vector',p):raise ValueError('no matching granted vector proposal')
        e=self.embodiment
        r=e.observe(p,value,denied=denied);x=self.encode(p)
        self.pending=None
        self.events.append({'kind':'direct_receipt','digest':r.digest,'phase':self.stage})
        if self.stage=='warm':return r
        for k,c in enumerate(e.channels):
            y=None if denied else r.value[k]
            a=self.cognitive[c]
            phase='audit' if c in self.audits.get('cognitive',()) else 'development'
            a.observe(self.source.name,x,y,denied=denied,phase=phase)
            if c in self.reflective:self.reflective[c].observe(self.source.name,x,y,denied=denied)
        if self.stage in ('reflective','validation') and len(e.receipts)<len(e.legal):
            # Only an actual precommitted reflective audit can export a term.
            # Rebuild the cognitive bank with the new term and all direct
            # receipts. A distinct later audit is required before retention.
            for c,a in self.reflective.items():
                if c in self.references:continue
                try:ref=a.propose_reference('reflective:'+c)
                except ValueError:continue
                old=self.cognitive[c]
                self.references[c]=ref
                self.cognitive[c]=self._new_cognitive(c,(*old.references,ref))
                self.bridge.append({'channel':c,'reference':asdict(ref),'through_receipt':r.digest})
        self.stage='validation'
        return r

    def organize(self):
        """Transfer actual embodiment receipts into Stage 3 with origin hashes."""
        if self.stage not in ('reflective','validation') or self.pending is not None:raise ValueError('not ready for organization')
        e=self.embodiment
        # Only already attempted vector points can be imported; the relation
        # policy may request additional parity measurements, not hidden vectors.
        legal=[Probe(self.source.name,(c,),e.index[r.pair]) for r in e.receipts for c in e.channels]
        pair=tuple(sorted(e.channels))
        legal.extend(Probe(self.source.name,pair,i) for i in self.relations)
        self._joint_cache=None
        self.organization=OrganizedInquiry(e.channels,(len(e.actions),len(e.contexts)),(self.source,),legal,
            budget=len(e.receipts)*len(e.channels)+len(self.relations),policy='adaptive' if self.relation_policy=='union' else self.relation_policy,mode='adaptive',seed=self.seed,work_limit=20_000_000)
        import_embodiment(self.organization,e)
        self.stage='organized'

    def choose_relation(self):
        if self.stage!='organized' or self.pending is not None:raise ValueError('not ready for relation')
        if self.relation_policy=='union':
            bank=self.joint_bank()
            seen={r.probe for r in self.organization.receipts}
            options=[q for q in self.organization.legal if len(q.tasks)==2 and q not in seen and self.source.calibrated]
            if bank['status']!='complete' or not options:return None
            ranked=[]
            for q in options:
                ones=sum((a[q.point]^b[q.point]) for a,b in bank['assignments'])
                zeros=len(bank['assignments'])-ones
                self.work['union_checks']+=len(bank['assignments'])
                ranked.append((zeros*ones,q,zeros,ones))
            score,p,zeros,ones=min(ranked,key=lambda r:(-r[0],r[1]))
            self.events.append({'kind':'union_relation_proposal','probe':asdict(p),'zeros':zeros,'ones':ones,
                                'options':tuple({'probe':asdict(q),'zeros':z,'ones':o} for _,q,z,o in ranked)})
        else:p=self.organization.choose()
        if p is not None:
            if len(p.tasks)!=2:raise RuntimeError('unexpected direct probe after import')
            self.pending=('relation',p)
        return p

    def observe_relation(self,p,value=None,*,denied=False):
        if self.pending!=('relation',p):raise ValueError('no matching relation proposal')
        r=self.organization.observe(p,value,denied=denied);self.pending=None;self._joint_cache=None
        self.events.append({'kind':'relation_receipt','digest':r.digest})
        return r

    def joint_bank(self):
        """Exact union of binary finite-domain behaviors, with origin classes.

        No intersection of model grammars, syntax vote, or exclusion of a live
        hypothesis merely because another family cannot express it. Direct
        evidence and actual XOR receipts filter the union. Two channels and
        six points cap enumeration at 64**2 assignments. A truncated required
        search, missing calibration, or contradictory evidence blocks readout.
        """
        if self.organization is None:raise ValueError('organization required')
        if self._joint_cache is not None:return self._joint_cache
        e=self.embodiment; size=len(self.domain)
        base={'status':'incomplete','domains':{},'assignments':(),'origins':{}}
        if not e.rows:return dict(base,status='no_calibrated_evidence')
        if e.conflicts:return dict(base,status='contradictory_observations')
        origins={};domains={}
        constraints=[r for r in self.organization.receipts if r.calibrated and not r.denied]
        for c in e.channels:
            r=self.reflective.get(c);a=self.cognitive[c]
            if r is None or r.truncated or r.level!=r.depth or not a.complete:
                return base
            if r.conflicts or a.status=='suspect_observation':return dict(base,status='contradictory_observations')
            table={}
            def add(sig,origin):
                if len(sig)==size and all(type(v) is int and v in (0,1) for v in sig):
                    table.setdefault(sig,set()).add(origin)
            for sig in e.catalog:add(sig,'factor')
            for sig in r.models:add(sig,'reflective')
            for _,sig in a._models.values():add(sig,'cognitive')
            # Every class is rechecked from actual direct receipts. Retain
            # origin counts even for eliminated classes in the exported ledger.
            unary=[q for q in constraints if q.probe.tasks==(c,)]
            self.work['union_checks']+=len(table)*len(unary)
            domains[c]=tuple(sig for sig in sorted(table) if all(sig[q.probe.point]==q.value for q in unary))
            origins[c]=tuple((sig,tuple(sorted(table[sig]))) for sig in sorted(table))
        relations=[q for q in constraints if len(q.probe.tasks)==2]
        a,b=e.channels;assignments=[]
        for x in domains[a]:
            for y in domains[b]:
                self.work['union_checks']+=1+len(relations)
                # XOR symmetric, so the alphabetical ordering of the probe
                # task tuple is immaterial. Do not use forecast values here.
                if all((x[q.probe.point]^y[q.probe.point])==q.value for q in relations):
                    assignments.append((x,y))
        result={'status':'complete' if assignments else 'refuted','domains':domains,
                'assignments':tuple(assignments),'origins':origins}
        self._joint_cache=result
        return result

    def _compatible_proposals(self,proposals):
        bank=self.joint_bank()
        if bank['status']!='complete':return False
        for c,ref in proposals.items():
            k=self.embodiment.channels.index(c)
            signature=tuple(st.evaluate(ref.term,x,{}) for x in self.domain)
            self.work['retention_checks']+=len(self.domain)+len(bank['assignments'])
            # An audited scalar term is not retained as a resolved law when
            # any live class in the expanded joint bank predicts differently.
            if {v[k] for v in bank['assignments']}!={signature}:return False
        return True

    def consolidate(self):
        """Retain only fresh-audited, mutually compatible scalar proposals."""
        if self.stage!='organized' or self.pending is not None:raise ValueError('not ready for consolidation')
        proposals={}
        for c,a in self.cognitive.items():
            context=self.memory_context+':'+c
            if any(e['context']==context for e in self.memory._episodes.values()):
                try:self.memory.review(context,a)
                except ValueError as exc:self.memory_errors[c]='review: '+str(exc);continue
            try:proposals[c]=a.propose_reference('integrated:'+c)
            except ValueError as exc:self.memory_errors[c]=str(exc)
        for c,ref in proposals.items():
            if self._compatible_proposals({c:ref}):
                try:self.retained[c]=self.memory.retain(self.memory_context+':'+c,self.cognitive[c],'integrated:'+c)
                except ValueError as exc:self.memory_errors[c]=str(exc)
            else:self.memory_errors[c]='joint representation still disputed or refuted'
        self.stage='complete'

    def forecast(self,channel,x):
        """Conservative intersection of readouts, not new evidence or authority."""
        if self.stage not in ('organized','complete') or channel not in self.cognitive or x not in self.domain:
            raise ValueError('outside integrated forecast grant')
        e=self.embodiment
        b=e.forecast(channel,self.decode(x));o=self.organization.forecast((channel,),self.domain.index(x))
        r=self.reflective[channel].forecast(x) if channel in self.reflective else {'value':None,'status':'unavailable'}
        try:c=self.cognitive[channel].forecast(x)
        except WorkLimit:c={'value':None,'status':'work_exhausted'}
        parts={'embodiment':b,'organization':o,'reflection':r,'memory_candidate_bank':c}
        # Compare old strict agreement as an ablation, not the final policy.
        applicable=(o,r,c)
        values=[v.get('value') for v in applicable]
        unanimous=(not e.conflicts and all(v.get('status')=='conditional_agreement' for v in applicable)
                   and len(set(values))==1 and (b['value'] is None or b['value']==values[0]))
        strict={'value':values[0] if unanimous else None,'status':'conditional_agreement' if unanimous else 'unresolved_cross_model_scope'}
        bank=self.joint_bank();pos=self.domain.index(x);k=e.channels.index(channel)
        self.work['union_checks']+=len(bank['assignments'])
        votes={a[k][pos] for a in bank['assignments']}
        result=next(iter(votes)) if bank['status']=='complete' and len(votes)==1 else None
        return {'value':result,'status':'conditional_agreement' if result is not None else 'disputed' if bank['status']=='complete' else bank['status'],
                'parts':dict(parts,strict_agreement=strict),'joint_count':len(bank['assignments']),
                'authorization':False,'independent_sources':False}

    def inspect_support(self,channel,x):
        """Exact countermodel envelope for this tiny binary table contract.

        Independent of the three generated languages. Enumerates all total
        binary tables on the declared domain, never uses hidden truth, and
        returns a concrete evidence-compatible contrary witness if one exists.
        This is a diagnostic, not an improved predictor or a general proof of
        open-world safety. The caller's calibration assumptions still matter.
        """
        if self.stage not in ('organized','complete') or channel not in self.cognitive or x not in self.domain:
            raise ValueError('outside support inspection scope')
        e=self.embodiment;size=len(self.domain);k=e.channels.index(channel);pos=self.domain.index(x)
        constraints=[r for r in self.organization.receipts if r.calibrated and not r.denied]
        out={'value':None,'evidence_only_value':None,'countermodel':None,'legal_discriminators':(),
             'generated_assignments':0,'unrestricted_assignments':0,'authorization':False,
             'scope':'all total binary tables on the declared finite domain'}
        if not constraints:return dict(out,status='no_calibrated_evidence')
        domains=[]
        for c in e.channels:
            unary=[r for r in constraints if r.probe.tasks==(c,)]
            domains.append(tuple(s for s in product((0,1),repeat=size) if all(s[r.probe.point]==r.value for r in unary)))
        rel=[r for r in constraints if len(r.probe.tasks)==2]
        shadow=tuple((a,b) for a,b in product(*domains) if all((a[r.probe.point]^b[r.probe.point])==r.value for r in rel))
        out['unrestricted_assignments']=len(shadow)
        if not shadow:return dict(out,status='contradictory_calibrated_constraints')
        values={a[k][pos] for a in shadow};out['evidence_only_value']=next(iter(values)) if len(values)==1 else None
        bank=self.joint_bank();generated=bank['assignments'];out['generated_assignments']=len(generated)
        if bank['status']!='complete':return dict(out,status='generated_bank_unavailable')
        proposed={a[k][pos] for a in generated}
        if len(proposed)!=1:return dict(out,status='generated_disputed')
        value=next(iter(proposed));out['value']=value
        counter=next((a for a in shadow if a[k][pos]!=value),None)
        if counter is None:return dict(out,status='entailed_within_binary_contract')
        representative=generated[0];out['countermodel']=counter
        # Witness contrast is not a general experiment guarantee. Offer only
        # still-unattempted direct and parity measurements under the original
        # grants, with no implicit execution or permission expansion.
        seen={self.encode(r.pair) for r in e.receipts};contrasts=[]
        for p in self.direct:
            i=self.domain.index(p)
            if p not in seen and tuple(s[i] for s in representative)!=tuple(s[i] for s in counter):
                contrasts.append({'kind':'direct','point':p})
        seen_rel={r.probe.point for r in self.organization.receipts if len(r.probe.tasks)==2}
        for i in self.relations:
            if i not in seen_rel and (representative[0][i]^representative[1][i])!=(counter[0][i]^counter[1][i]):
                contrasts.append({'kind':'relation','point':self.domain[i]})
        out['legal_discriminators']=tuple(contrasts)
        return dict(out,status='countermodel_survives')

    def evidence(self):
        return {'stage':self.stage,'source':asdict(self.source),'embodiment':self.embodiment.evidence(),
                'organization':self.organization.export() if self.organization else None,
                'reflection':{c:a.evidence() for c,a in self.reflective.items()},
                'cognitive':{c:a.snapshot().decode('ascii') for c,a in self.cognitive.items()},
                'events':self.events,'retrieval':self.retrieval,'bridge':self.bridge,'retained':self.retained,
                'memory_errors':self.memory_errors,'work':self.work,'memory_report':self.memory.report(),
                'joint_bank':self.joint_bank() if self.organization else None}

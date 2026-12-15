"""Host-mediated JSON-lines interface for predictive world-model learning.

During learn/monitor the host receives experiment requests, resets its own
permitted environment, and returns one observation per action plus the initial
observation. No arbitrary external action execution is supplied by this CLI.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .adaptive import Authority
from .predictive_grounding import ConceptLexicon, Grant, GroundingEpisode, ResourceStop
from .grounding_refinement import RefinedGroundingEpisode


class Session:
    def __init__(self, callback, authority=None):
        self.callback = callback
        self.authority = authority
        self.episode = None
        self.lexicon = None
        self.archive = []

    def _auth(self):
        if self.authority is None:
            raise ValueError('host-only authority registry required for promotion')
        return self.authority

    def _archive(self):
        if self.episode is not None:
            self.archive.append(self._entry())

    def _entry(self):
        e = self.episode
        return {'episode': e.key, 'strategy': type(e).__name__, 'report': e.report(),
                'model': None if e.promoted is None else e.promoted.record(),
                'events': e.events, 'lexical_events': [] if self.lexicon is None else self.lexicon.events}

    def execute(self, req):
        command = req['command']
        if command == 'begin':
            strategy = req.get('strategy', 'refined')
            if strategy not in ('prefix','refined'):
                raise ValueError('unknown representation refinement strategy')
            cls = RefinedGroundingEpisode if strategy == 'refined' else GroundingEpisode
            new = cls(req['key'], req['actions'], seed=req.get('seed',0), probes=req.get('probes',96),
                      prior_suffixes=req.get('prior_suffixes',()))
            self._archive(); self.episode = new; self.lexicon = None
            return new.report()
        if self.episode is None:
            raise ValueError('begin a grounding episode first')
        e = self.episode
        if command == 'learn': return e.learn(self.callback, Grant(**req['grant']))
        if command == 'report': return e.report()
        if command == 'freeze': return e.freeze()
        if command == 'audit': return e.audit(self._auth(), req['receipts'], minimum=req.get('minimum',3))
        if command == 'predict': return {'prediction':e.predict(req['history'])}
        if command == 'concepts': return e.concepts()
        if command == 'plan': return e.plan(req['history'],req['concept'],max_steps=req['max_steps'],work=req['work'])
        if command == 'compress': return e.synthesize_transition(req['action'],req['grant'])
        if command == 'monitor': return {'retained':e.monitor(req['experiment'],self.callback,Grant(**req['grant'])),'report':e.report()}
        if command == 'restart':
            new = e.restart(seed=req.get('seed',0)); self._archive(); self.episode = new; self.lexicon = None
            return new.report()
        if command == 'ledger': return {'previous':self.archive,'current':self._entry()}
        if command == 'save_ledger':
            # Explicit host destination, no overwrite or trusted-state import.
            with Path(req['path']).open('x',encoding='utf-8',newline='\n') as stream:
                json.dump({'previous':self.archive,'current':self._entry()},stream,allow_nan=False);stream.write('\n')
            return {'saved':True}
        if command.startswith('word_'):
            if self.lexicon is None: self.lexicon = ConceptLexicon(e)
            lex = self.lexicon; token = req['token']
            if command == 'word_fit': return {'candidates':lex.fit(token,req['demonstrations'])}
            if command == 'word_expand': return lex.expand(token,max_depth=req['max_depth'],work=req['work'])
            if command == 'word_query': return lex.propose(token,max_steps=req['max_steps'],work=req['work'])
            if command == 'word_freeze': return lex.freeze(token)
            if command == 'word_audit': return lex.audit(token,self._auth(),req['receipts'],minimum=req.get('minimum',3))
            if command == 'word_predict': return {'prediction':lex.predict(token,req['history'])}
            if command == 'word_plan': return lex.plan(token,req['history'],max_steps=req['max_steps'],work=req['work'])
        raise ValueError('unknown grounding command')


def serve(source, sink, authority=None):
    def emit(value):
        print(json.dumps(value,allow_nan=False),file=sink,flush=True)
    def measure(experiment):
        emit({'event':'experiment_request','reset_required':True,'actions':experiment})
        line=source.readline()
        if not line:
            raise ResourceStop('host closed the measurement channel')
        response=json.loads(line)
        if not isinstance(response,dict) or set(response) != {'observations'}:
            raise ResourceStop('host denied or did not supply a measurement')
        return response['observations']
    session=Session(measure,authority)
    for line in source:
        try:
            request=json.loads(line)
            if not isinstance(request,dict): raise ValueError('command object required')
            result=session.execute(request)
            emit({'event':'result','result':result})
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,ArithmeticError,ResourceStop,RecursionError) as exc:
            emit({'event':'error','error':str(exc)})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authority',help='optional host-only JSON registry (required to audit/promote)')
    args=parser.parse_args(); authority=None
    if args.authority:
        registry=json.loads(Path(args.authority).read_text(encoding='utf-8'))
        authority=Authority({name:(bytes.fromhex(v['key_hex']),v['roots']) for name,v in registry.items()})
    serve(sys.stdin,sys.stdout,authority)


if __name__=='__main__':main()

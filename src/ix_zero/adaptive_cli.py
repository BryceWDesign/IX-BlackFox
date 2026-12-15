"""JSON-lines adaptive learner. Observer credentials belong to the host."""
import argparse
import json
from pathlib import Path
import sys
from .adaptive import Authority
from .adaptive_workspace import AdaptiveWorkspace


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--authority',required=True,help='host-only JSON source registry');p.add_argument('--load');p.add_argument('--expected-head');p.add_argument('--evaluation-limit',type=int,default=250000);p.add_argument('--journal-limit',type=int,default=20000000);a=p.parse_args()
    source=json.loads(Path(a.authority).read_text(encoding='utf-8'))
    authority=Authority({k:(bytes.fromhex(v['key_hex']),v['roots']) for k,v in source.items()})
    limits={'evaluation_limit':a.evaluation_limit,'journal_limit':a.journal_limit}
    w=AdaptiveWorkspace.load(a.load,authority,expected_head=a.expected_head,**limits) if a.load else AdaptiveWorkspace(authority,**limits)
    for line in sys.stdin:
        try:
            req=json.loads(line)
            if req['command']=='save':result={'saved':True,'head':w.save(req['path'])}
            else:result=w.execute(req)
            print(json.dumps(result,allow_nan=False),flush=True)
        except (ValueError,TypeError,KeyError,IndexError,OSError,AttributeError,ArithmeticError,RecursionError) as e:
            print(json.dumps({'status':'error','error':str(e)}),flush=True)


if __name__=='__main__':main()

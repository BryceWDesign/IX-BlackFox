"""Hash and enumerate source declarations in the three supplied donor ZIPs.

This is an auditable inventory, not semantic or functional parity. Python
syntax is parsed; Julia/Ada declaration lists are conservative text matches.
No donor code is executed, copied, or granted additional licensing here.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def sha(data):return hashlib.sha256(data).hexdigest()


def inventory(archive,donor):
    p=Path(archive);rows=[]
    with zipfile.ZipFile(p) as z:
        for info in sorted(z.infolist(),key=lambda v:v.filename):
            if info.is_dir():continue
            parts=info.filename.split('/');rel='/'.join(parts[1:])
            if not rel.startswith(('src/','ada/src/','vendor/IXBlackFoxAGI/src/','vendor/IXBlackFoxAGI/ada/src/')) or not rel.endswith(('.py','.jl','.adb','.ads')):continue
            if info.file_size>4_000_000:raise ValueError('source member too large')
            blob=z.read(info);text=blob.decode('utf-8-sig');defs=[];kind='syntax_declarations_only'
            if rel.endswith('.py'):
                tree=ast.parse(text,filename=rel)
                for n in tree.body:
                    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                        defs.append({'name':n.name,'kind':type(n).__name__,'methods':[m.name for m in n.body if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef))] if isinstance(n,ast.ClassDef) else []})
            else:
                kind='approximate_text_declarations'
                pattern=r'^\s*(?:mutable\s+)?(struct|function|macro|module|procedure|package\s+body|package)\s+([\w!.]+)'
                defs=[{'kind':k,'name':n} for k,n in re.findall(pattern,text,re.M|re.I)]
            local=None
            if donor=='IX-Sally' and rel.startswith('src/ix_sally/'):
                candidate=ROOT/'ix_zero'/'_sally_vendor'/rel.removeprefix('src/ix_sally/')
                if candidate.is_file():
                    b=candidate.read_bytes();local={'path':candidate.relative_to(ROOT).as_posix(),'sha256':sha(b),'identical_bytes':b==blob,'claim':'direct filename counterpart, not parity'}
            rows.append({'path':rel,'sha256':sha(blob),'bytes':len(blob),'declaration_method':kind,'declarations':defs,'direct_vendored_counterpart':local})
    return {'donor':donor,'archive':p.name,'archive_sha256':sha(p.read_bytes()),'source_members':len(rows),'direct_counterparts':sum(r['direct_vendored_counterpart'] is not None for r in rows),'rows':rows,'parity_certified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sally',required=True);p.add_argument('--blackfox',required=True);p.add_argument('--agi',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    result={'donors':[inventory(a.sally,'IX-Sally'),inventory(a.blackfox,'IX-BlackFox-AGI'),inventory(a.agi,'IX-AGI')],'claim':'source inventory only; no native Julia/Ada execution or complete functional parity; separately preserved donor licenses govern reuse'}
    Path(a.output).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()

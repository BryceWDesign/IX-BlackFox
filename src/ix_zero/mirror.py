"""Read-only structural self-observation and evidence-linked research requests.

AST inspection identifies definitions, local imports and calls, not source-code
meaning or causal completeness. No source mutation or dynamic execution.
"""
import ast
from collections import Counter
import hashlib
from pathlib import Path


def inspect_architecture(workspace):
    root=Path(__file__).resolve().parent
    modules={}
    for file in sorted(root.rglob('*.py')):
        blob=file.read_bytes();tree=ast.parse(blob,filename=file.name)
        imports=sorted({n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==1})
        definitions=[]
        for n in tree.body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                methods=[m.name for m in n.body if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef))] if isinstance(n,ast.ClassDef) else []
                calls=sorted({c.func.id if isinstance(c.func,ast.Name) else c.func.attr for c in ast.walk(n) if isinstance(c,ast.Call) and isinstance(c.func,(ast.Name,ast.Attribute))})
                definitions.append({'name':n.name,'kind':type(n).__name__,'methods':methods,'call_names':calls})
        modules['.'.join(file.relative_to(root).with_suffix('').parts)]={'sha256':hashlib.sha256(blob).hexdigest(),'imports':imports,'definitions':definitions}
    requests=[]
    for row in workspace.inventive.history:
        if 'report' in row and not row['report']['promoted']:
            report=row['report'];requests.append({'skill':row['key'],'observed_reason':report['reason'],'request':report['request']})
        if 'challenge' in row and not row['challenge']['consistent']:
            requests.append({'skill':row['key'],'observed_reason':row['challenge'].get('reason','prediction_contradiction'),'request':row['challenge'].get('request',{'kind':'fresh_scope_or_representation'})})
    for row in workspace.representations.history:
        if row.get('request'):requests.append({'skill':row['key'],'observed_reason':row['reason'],'request':row['request']})
        if 'consistent' in row and not row['consistent']:requests.append({'skill':row['key'],'observed_reason':'prediction_contradiction','request':{'kind':'fresh_evidence_or_larger_representation_search'}})
    for row in workspace.structures.history:
        if row.get('request'):requests.append({'skill':row['key'],'observed_reason':row['reason'],'request':row['request']})
        if 'consistent' in row and not row['consistent']:requests.append({'skill':row['key'],'observed_reason':'structural_prediction_contradiction','request':{'kind':'fresh_structural_evidence'}})
    counts=Counter(r['request']['kind'] for r in requests if r['request'])
    next_request=None if not counts else {'kind':min(counts,key=lambda k:(-counts[k],k)),'basis':'frequency of recorded unresolved requests; not calibrated research utility'}
    return {'next_research_request':next_request,'modules':modules,'runtime':{'inventive_skills':len(workspace.inventive.skills),'active_skills':sum(v is not None for v in workspace.inventive.skills.values()),'invented_representations':sum(v is not None for v in workspace.representations.models.values()),'structural_productions':sum(v is not None for v in workspace.structures.models.values())},'research_requests':requests,'semantic_self_comprehension':False,'source_mutation':False,'claim':'structural AST and recorded behavior, not causal semantic self-understanding'}

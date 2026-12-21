"""Create a pinned synthetic PRD/approved-Intent/Plan crosswalk for a fixture."""
import argparse
from pathlib import Path
import json

from eval_core import read_json
from run_selected import sha256, write_json
import traceability


def prepare(root,binding_path,output,prd=None,intent=None,plan=None,intent_id='i100',plan_id='p1000',current_intent=None):
    root=root.resolve();binding_path=binding_path.resolve();output=output.resolve()
    if not binding_path.is_relative_to(root) or not output.is_relative_to(root) or output.exists():
        raise ValueError('binding and new output must be within fixture root')
    binding,_=read_json(binding_path)
    if binding.get('mode')!='synthetic' or not str(binding.get('source_ref','')).startswith('fixture://'):
        raise ValueError('synthetic binding required')
    supplied=(prd,intent,plan)
    if any(supplied) and not all(supplied):raise ValueError('provide all three source documents')
    if not any(supplied):
        prd=output.with_name(output.stem+'-prd.md');intent=output.with_name(output.stem+'-intent.md');plan=output.with_name(output.stem+'-plan.md')
        for p in (prd,intent,plan):
            if p.exists():raise ValueError('synthetic source file already exists')
        prd.write_text('# Synthetic onboarding PRD\n')
        intent.write_text('---\nid: '+intent_id+'\n---\nPRD-SHA256: '+sha256(prd.read_bytes())+'\n')
        plan.write_text('---\nid: '+plan_id+'\nintent: '+intent_id+'\n---\nIntent-SHA256: '+sha256(intent.read_bytes())+'\n')
    paths=[p.resolve(strict=True) for p in (prd,intent,plan,current_intent or intent)]
    if any(not p.is_file() or not p.is_relative_to(root) for p in paths):raise ValueError('source documents must be inside fixture root')
    items=[{'path':p.relative_to(root).as_posix(),'sha256':sha256(p.read_bytes())} for p in paths]
    items[1]['id']=intent_id;items[2]['id']=plan_id
    record={'schema_version':1,'mode':'synthetic','target':binding['target'],
            'candidate_fingerprint':binding['candidate_fingerprint'],'prd':items[0],'intent':items[1],'plan':items[2],
            'current_intent':items[3]}
    write_json(output,record)
    digest=sha256(output.read_bytes())
    traceability.verify(root,output.relative_to(root).as_posix(),digest,binding['target'],binding['candidate_fingerprint'])
    return {'traceability':output.relative_to(root).as_posix(),'traceability_sha256':digest,
            'limitation':'synthetic file linkage, not official approval or source provenance'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','binding','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('prd','intent','plan'):p.add_argument('--'+name,type=Path)
    p.add_argument('--current-intent',type=Path)
    p.add_argument('--intent-id',default='i100');p.add_argument('--plan-id',default='p1000')
    a=p.parse_args();print(json.dumps(prepare(a.root,a.binding,a.output,a.prd,a.intent,a.plan,a.intent_id,a.plan_id,a.current_intent),indent=2))

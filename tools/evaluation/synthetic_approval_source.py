"""Generate separate, self-reported synthetic decision and authority snapshots."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from eval_core import read_json
from run_selected import sha256, write_json
from approval_source import POLICY_PATH
import synthetic_traceability
import traceability


def prepare(root,binding_path,manifest_path,decision_path,authority_path,trace_path=None,expected_trace_sha256=None):
    root=root.resolve(); paths=[p.resolve() for p in (binding_path,manifest_path,decision_path,authority_path)]
    if any(not p.is_relative_to(root) for p in paths) or paths[2].exists() or paths[3].exists():
        raise ValueError('fixture inputs and new outputs must be inside root')
    binding,_=read_json(paths[0]);manifest,_=read_json(paths[1]);policy,_=read_json(POLICY_PATH)
    if binding.get('mode')!='synthetic' or not str(binding.get('source_ref','')).startswith('fixture://'):
        raise ValueError('synthetic binding required')
    if not isinstance(manifest.get('applicability'),list):raise ValueError('applicability records required')
    target=binding['target'];candidate=binding['candidate_fingerprint'];now=datetime.now(timezone.utc)
    if trace_path is None:
        trace_path=paths[2].with_name(paths[2].stem+'-traceability.json')
        trace_meta=synthetic_traceability.prepare(root,paths[0],trace_path)
        expected_trace_sha256=trace_meta['traceability_sha256']
    else:
        trace_path=trace_path.resolve(strict=True)
        if not trace_path.is_relative_to(root):raise ValueError('traceability must be inside root')
    subjects=traceability.verify(root,trace_path.relative_to(root).as_posix(),expected_trace_sha256,target,candidate)['subjects']
    fetched=now.isoformat(); observed=(now-timedelta(minutes=1)).isoformat();expires=(now+timedelta(hours=1)).isoformat()
    decision_revision='fixture://revision/decision-source-1'; authority_revision='fixture://revision/authority-source-1'
    event_rows=[]
    for key,config in policy['gate_decisions'].items():
        role=config['roles'][0];event_rows.append({'decision_key':key,'actor':'fixture-'+role,'role':role,'actor_type':'human',
            'status':config['status'],'state':'current','source_ref':'fixture://decision/'+key,'subject':subjects[config['subject_kind']],'target':target,
            'candidate_fingerprint':candidate,'observed_at':observed,'expires_at':expires,'source_revision':decision_revision})
    for row in manifest['applicability']:
        if isinstance(row,dict) and row.get('status')=='N/A':
            d=row.get('decision')
            if not isinstance(d,dict):continue
            event_rows.append({'decision_key':'applicability:'+row['id'],'actor':d.get('actor'),'role':d.get('role'),
                'actor_type':d.get('actor_type'),'status':d.get('status'),'state':d.get('state'),
                'source_ref':d.get('source_ref'),'target':d.get('target'),'candidate_fingerprint':candidate,
                'observed_at':d.get('observed_at'),'expires_at':d.get('expires_at'),'source_revision':decision_revision})
    persons=[];grants=[]
    for e in event_rows:
        if not any(p['id']==e['actor'] for p in persons):persons.append({'id':e['actor'],'type':'human','state':'active'})
        grants.append({'actor':e['actor'],'role':e['role'],'decision_key':e['decision_key'],'target':target,
                       'state':'current','source_revision':authority_revision,'valid_from':(now-timedelta(hours=1)).isoformat(),
                       'valid_until':(now+timedelta(hours=1)).isoformat()})
    decisions={'schema_version':1,'mode':'synthetic','source_ref':policy['decision_source'],
               'fetch_status':'complete','fetched_at':fetched,'revision':decision_revision,'events':event_rows}
    authority={'schema_version':1,'mode':'synthetic','source_ref':policy['authority_source'],
               'fetch_status':'complete','fetched_at':fetched,'revision':authority_revision,'identities':persons,'mandates':grants}
    write_json(paths[2],decisions);write_json(paths[3],authority)
    return {'decision_snapshot':paths[2].relative_to(root).as_posix(),
            'authority_snapshot':paths[3].relative_to(root).as_posix(),
            'policy_sha256':sha256(POLICY_PATH.read_bytes()),
            'traceability':trace_path.relative_to(root).as_posix(),'traceability_sha256':expected_trace_sha256,
            'limitation':'synthetic self-reported sources, not identity or human authority'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','binding','manifest','decisions','authority'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--traceability',type=Path);p.add_argument('--expected-traceability-sha256')
    a=p.parse_args();print(json.dumps(prepare(a.root,a.binding,a.manifest,a.decisions,a.authority,a.traceability,a.expected_traceability_sha256),indent=2))

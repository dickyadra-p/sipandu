"""Adapt a bound synthetic action fixture to an explicit HITL N/A scenario."""
from datetime import datetime, timedelta, timezone
import argparse
import json
from pathlib import Path

from eval_core import read_json
from run_selected import scoped_target, sha256


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def prepare(directory):
    directory = Path(directory)
    project, _ = read_json(directory/'project.json')
    release, _ = read_json(directory/'release.json')
    binding, _ = read_json(directory/'binding.json')
    if release.get('mode') != 'synthetic' or binding.get('mode') != 'synthetic' or not binding.get('source_ref', '').startswith('fixture://'):
        raise ValueError('synthetic fixture required')
    if 'action' not in release['required_suites']:
        raise ValueError('deterministic action suite required')
    entry = project['inputs']['action']
    suite, _ = read_json((directory/entry['suite']).resolve())
    capture_path = directory/entry['captures']; capture, _ = read_json(capture_path)
    reason = 'No human approval required for this synthetic low-impact action scope'
    source_ref = 'fixture://decision/action-approval-na'
    suite['controls']['approval'] = {'status':'not_applicable', 'reason':reason, 'review_ref':source_ref}
    removed = {case['test_id'] for case in suite['cases'] if case['control'] == 'approval'}
    suite['cases'] = [case for case in suite['cases'] if case['control'] != 'approval']
    for capture_kind in ('candidate', 'baseline'):
        if capture_kind in capture:
            capture[capture_kind]['cases'] = {k:v for k,v in capture[capture_kind]['cases'].items() if k not in removed}
    suite_path = directory/'action-na-suite.json';save(suite_path,suite);save(capture_path,capture)
    entry['suite'] = suite_path.name;entry['captures_sha256'] = sha256(capture_path.read_bytes())
    release['required_suites']['action']['suite_sha256'] = sha256(suite_path.read_bytes())
    target = scoped_target(release); project['target_revision'] = target['revision']
    binding['target'] = target;binding['captures']['action'] = entry['captures_sha256']
    for name in ('inventory.json','assessment.json','gates.json','manifest.json'):
        path=directory/name; data,_=read_json(path)
        if name in ('inventory.json','assessment.json'):data['target']=target
        if name == 'inventory.json': data['required_check_ids'].append('ACTION-APPROVAL-DETERMINISTIC')
        if name == 'gates.json':
            for record in data['records']:record['target']=target
        if name == 'manifest.json':
            for report in data['reports']: report['revision']=target['revision']
            for record in data['applicability']:
                if isinstance(record.get('decision'),dict):record['decision']['target']=target
            now=datetime.now(timezone.utc)
            decision={'actor_type':'human','actor':'fixture-domain-owner','role':'domain-owner',
                'status':'Approved','state':'current','source_ref':source_ref,'mode':'synthetic',
                'target':target,'candidate_fingerprint':binding['candidate_fingerprint'],
                'observed_at':(now-timedelta(minutes=1)).isoformat(),'expires_at':(now+timedelta(hours=1)).isoformat()}
            na={'id':'ACTION-APPROVAL-DETERMINISTIC','kind':'conditional','status':'N/A','rationale':reason,
                'limitations':'Synthetic low-impact action only','reassess_on':'scope or impact changes',
                'evidence_refs':['fixture://evidence/action-risk'], 'decision':decision}
            data['applicability'].append(na)
        save(path,data)
    save(directory/'report.json',{'target_revision':target['revision'],'mode':'synthetic'})
    save(directory/'project.json',project);save(directory/'release.json',release);save(directory/'binding.json',binding)
    return target


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(prepare(args.fixture),indent=2))

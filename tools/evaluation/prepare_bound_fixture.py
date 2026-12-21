"""Create reproducible synthetic-only inputs for testing catalog and candidate binding."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from gate_check import POLICIES
from eval_core import read_json
from run_selected import DEFAULT_PROJECT, PROFILES, scoped_target, sha256, write_json
from candidate_binding import identity
from catalog import PATH as CATALOG_PATH, required_topics


def prepare(root, out, commit, include_gen=False, source_manifest=None, source_dir=None, action_kind='none'):
    root = root.resolve()
    out = out.resolve()
    if not out.is_relative_to(root) or out == root:
        raise ValueError('output must be a new directory within fixture root')
    out.mkdir(parents=True)
    project, _ = read_json(DEFAULT_PROJECT)
    demo = DEFAULT_PROJECT.parent
    release, _ = read_json(demo / project['target'])
    if action_kind not in ('none', 'deterministic', 'agentic', 'mixed'):
        raise ValueError('invalid synthetic action kind')
    if action_kind != 'none':
        release['project'] = 'synthetic-action-demo'
        release['scope'] = 'synthetic-' + action_kind + '-action-fixture'
        release['active_profiles'] = ['PROF-ACTION']
        release['required_suites'] = {}
        project['inputs'] = {}
        for name in ({'deterministic': ('action',), 'agentic': ('agentic',),
                      'mixed': ('action', 'agentic')}[action_kind]):
            suite = HERE / name / 'demo/suite.json'
            capture = HERE / name / 'demo/captures.json'
            release['required_suites'][name] = {'fingerprint': '0' * 64,
                'suite_sha256': sha256(suite.read_bytes()), 'reason': 'synthetic action fixture'}
            project['inputs'][name] = {'suite': str(suite), 'captures': str(capture),
                                       'captures_sha256': sha256(capture.read_bytes())}
    if include_gen and 'PROF-GEN' not in release['active_profiles']:
        release['active_profiles'].append('PROF-GEN')
    # Mock material represents synthetic captured inputs, never a real build attestation.
    components = {}
    manifest = None
    if source_manifest or source_dir:
        if not source_manifest or not source_dir:
            raise ValueError('both source-manifest and source-dir are required')
        manifest, _ = read_json(source_manifest)
        if manifest.get('commit') != commit or manifest.get('environment') != 'local-dry-run':
            raise ValueError('source manifest must match the commit and local synthetic environment')
    for name in ('build', 'config', 'corpus', 'model', 'prompt', 'harness', 'tools-policy'):
        path = out / ('component-' + name + '.txt')
        if manifest and name in ('build', 'config', 'corpus'):
            entry = manifest['artifact' if name == 'build' else name]
            source = (source_dir.resolve() / entry['path']).resolve(strict=True)
            if not source.is_file() or not source.is_relative_to(source_dir.resolve()):
                raise ValueError('source component outside source directory')
            data = source.read_bytes()
            if sha256(data) != entry['sha256']:
                raise ValueError('source component hash mismatch: ' + name)
            path.write_bytes(data)
        else:
            path.write_text('synthetic-' + name + '-fixture-v1\n', encoding='utf-8')
        components[name] = {'path': path.relative_to(root).as_posix(), 'sha256': sha256(path.read_bytes())}
    candidate = identity(commit, {k:v['sha256'] for k,v in components.items()})
    captures = {}
    for name, entry in project['inputs'].items():
        source = (demo / entry['captures']).resolve()
        capture, _ = read_json(source)
        old_candidate = capture['candidate']['fingerprint']
        if name in ('action', 'agentic'):
            for observation in capture['candidate']['cases'].values():
                approval = observation.get('approval')
                if isinstance(approval, dict) and approval.get('target_fingerprint') == old_candidate:
                    approval['target_fingerprint'] = candidate
        capture['candidate']['fingerprint'] = candidate
        capture_path = out / (name + '-capture.json')
        write_json(capture_path, capture)
        entry['captures'] = capture_path.name
        entry['captures_sha256'] = sha256(capture_path.read_bytes())
        entry['suite'] = os.path.relpath((demo / entry['suite']).resolve(), out)
        captures[name] = entry['captures_sha256']
        release['required_suites'][name]['fingerprint'] = candidate
    write_json(out / 'release.json', release)
    target = scoped_target(release)
    write_json(out/'assessment.json', {'schema_version': 1, 'mode': 'synthetic', 'target': target,
        'profiles': {p: {'state': 'triggered' if p in release['active_profiles'] else 'not_triggered',
                         'reason': 'synthetic fixture scope', 'source_refs': ['fixture://scope']}
                     for p in PROFILES},
        'action_behavior': {'kind': action_kind, 'reason': 'synthetic fixture scope',
                            'source_refs': ['fixture://action-scope']}})
    project['target'] = 'release.json'
    project['target_revision'] = target['revision']
    project['gate_evidence'] = 'gates.json'
    write_json(out / 'project.json', project)
    now = datetime.now(timezone.utc)
    checks = {}
    for action in ('evaluate','promote'):
        checks.update(dict.fromkeys(POLICIES[action][0], 'Pass'))
    packet = {'schema_version':1,'records':[
        {'key':key,'id':f'SYN-BOUND-{i:02}','mode':'synthetic','target':target,'status':status,
         'state':'current','actor':'fixture-actor','reviewer':'fixture-reviewer',
         'source_ref':'fixture://gate/'+key,'observed_at':(now-timedelta(minutes=1)).isoformat(),
         'expires_at':(now+timedelta(hours=1)).isoformat()} for i,(key,status) in enumerate(checks.items())]}
    write_json(out/'gates.json',packet)
    prefix = out.relative_to(root).as_posix()
    (out/'requirements.md').write_text('REQ-001\n',encoding='utf-8')
    (out/'tests.md').write_text('TEST-001\n',encoding='utf-8')
    write_json(out/'report.json',{'target_revision':target['revision'],'mode':'synthetic'})
    cat_hash=sha256(CATALOG_PATH.read_bytes());required,_=required_topics(release,cat_hash)
    records=[{'id':x,'kind':'minimum' if x.startswith('CTRL-') else 'conditional','status':'Applicable'} for x in sorted(required)]
    records.append({'id':'OPTIONAL-PROVIDER','kind':'conditional','status':'N/A','rationale':'Replay has no provider call',
                    'limitations':'Synthetic replay only','reassess_on':'provider or scope changes','evidence_refs':['fixture://replay'],
                    'decision':{'actor_type':'human','actor':'fixture-owner','role':'domain-owner','status':'Approved',
                                'state':'current','source_ref':'fixture://approval','mode':'synthetic','target':target,
                                'candidate_fingerprint':candidate,
                                'observed_at':(now-timedelta(minutes=1)).isoformat(),
                                'expires_at':(now+timedelta(hours=1)).isoformat()}})
    manifest={'schema_version':1,'requirements':[{'id':'REQ-001','source':prefix+'/requirements.md',
              'tests':[{'id':'TEST-001','source':prefix+'/tests.md'}]}],
              'reports':[{'path':prefix+'/report.json','revision':target['revision'],'mode':'synthetic'}],
              'applicability':records}
    write_json(out/'manifest.json',manifest)
    write_json(out/'inventory.json',{'schema_version':1,'target':target,'mode':'synthetic',
               'active_profiles':release['active_profiles'],'source_ref':'fixture://inventory','catalog_sha256':cat_hash,
               'required_check_ids':[r['id'] for r in records]})
    write_json(out/'binding.json',{'schema_version':1,'mode':'synthetic','target':target,'source_commit':commit,
               'source_ref':'fixture://synthetic-build-capture','components':components,
               'candidate_fingerprint':candidate,'captures':captures})
    return {'target':target,'candidate_fingerprint':candidate,'catalog_sha256':cat_hash,'source_commit':commit}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path.cwd())
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--commit',required=True)
    p.add_argument('--with-gen',action='store_true')
    p.add_argument('--action-kind', choices=('none','deterministic','agentic','mixed'), default='none')
    p.add_argument('--source-manifest',type=Path)
    p.add_argument('--source-dir',type=Path)
    a=p.parse_args()
    try: print(json.dumps(prepare(a.root,a.output,a.commit,a.with_gen,a.source_manifest,a.source_dir,a.action_kind),indent=2))
    except (OSError,ValueError,TypeError,KeyError) as e:
        print('Error:',e,file=sys.stderr); return 2
    return 0

if __name__=='__main__':sys.exit(main())

"""Verify a separately pinned, portable synthetic onboarding gate packet.

This checks consistency of supplied fixture bytes, not actual provenance or human approval.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')


def instant(value):
    if not isinstance(value, str) or 'T' not in value:
        raise ValueError('timestamp with timezone required')
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.utcoffset() is None:
        raise ValueError('timestamp with timezone required')
    return parsed


def verify(root, expected_packet_sha256):
    root = Path(root).resolve(strict=True)
    if not re.fullmatch(r'[a-f0-9]{64}', expected_packet_sha256 or ''):
        raise ValueError('independent packet SHA-256 required')
    packet_bytes = (root / 'packet.json').read_bytes()
    if digest(packet_bytes) != expected_packet_sha256:
        raise ValueError('packet SHA-256 mismatch')
    packet = json.loads(packet_bytes)
    if packet.get('schema_version') != 1 or packet.get('mode') != 'synthetic':
        raise ValueError('only synthetic packet schema 1 supported')
    files = packet.get('files')
    if not isinstance(files, dict):
        raise ValueError('missing packet inventory')
    def file(name):
        if name not in files or not re.fullmatch(r'[a-f0-9]{64}', files[name]):
            raise ValueError('missing or invalid inventory entry: ' + name)
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('invalid packet path')
        path = (root / relative).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError('packet path outside root')
        data = path.read_bytes()
        if digest(data) != files[name]:
            raise ValueError('packet file SHA-256 mismatch: ' + name)
        return data
    def read(name):
        return json.loads(file(name))
    # Validate every listed file, including data retained solely for human review.
    for name in files:
        file(name)
    bind = read('fixture/binding.json')
    review = read('fixture/review/review.json')
    ci = read('fixture/review/ci-review.json')
    pin = read('fixture/review/pin-registry-review.json')
    registry = read('fixture/pin.json')
    manifest_a = read('dry/G3-manifest-A.json')
    manifest_b = read('dry/G3-manifest-B.json')
    decision = read('decision.json')
    if bind.get('mode') != 'synthetic' or decision.get('mode') != 'synthetic':
        raise ValueError('live records are not supported')
    if ci.get('verdict') != 'Pass' or ci.get('actual_release_approval') != 'Not run':
        raise ValueError('synthetic CI review must pass without claiming release approval')
    if (ci.get('binding_verdict') != 'Ready for review' or ci.get('traceability_verdict') != 'Ready for review'
            or ci.get('approval_source_verdict') != 'Ready for human review'
            or ci.get('pin_registry_verdict') != 'Ready for review'
            or pin.get('verdict') != 'Ready for review' or pin.get('role_overlap') is not True or pin.get('actual_approval') != 'Not run'):
        raise ValueError('two-person pin, binding, traceability and approval fixture required')
    if (ci.get('profile_report_sha256') != digest(file('fixture/review/review.json'))
            or ci.get('pin_registry_report_sha256') != digest(file('fixture/review/pin-registry-review.json'))
            or ci.get('pin_registry_sha256') != digest(file('fixture/pin.json'))
            or ci.get('traceability_sha256') != digest(file('fixture/trace.json'))):
        raise ValueError('CI review input or report hashes mismatch')
    hashes = {}
    for name, item in bind['components'].items():
        if not re.fullmatch(r'[a-z][a-z0-9-]*', name):
            raise ValueError('invalid component')
        actual = digest(file('fixture/component-' + name + '.txt'))
        if actual != item.get('sha256'):
            raise ValueError('binding component mismatch: ' + name)
        hashes[name] = actual
    commit = bind.get('source_commit')
    fingerprint = digest(canonical({'schema_version': 1, 'source_commit': commit, 'components': hashes}))
    if bind.get('candidate_fingerprint') != fingerprint or commit != manifest_a.get('commit'):
        raise ValueError('source commit or candidate fingerprint mismatch')
    if bind.get('target') != ci.get('target') or registry.get('candidate_fingerprint') != fingerprint:
        raise ValueError('binding target or registry candidate mismatch')
    comp = registry['compensation']
    confirm = comp['confirmation']
    owner = confirm['actor']
    comp_body = {key: value for key, value in comp.items() if key != 'confirmation'}
    actor_ids = {v['id'] for v in registry['actors'].values()} | {owner['id']}
    now = datetime.now(timezone.utc)
    confirmed = instant(confirm.get('confirmed_at'))
    mandate = owner.get('mandate', {})
    actors = registry.get('actors')
    if not isinstance(actors, dict) or set(actors) != {'candidate_author', 'pin_publisher', 'pin_reviewer'}:
        raise ValueError('synthetic role assertions missing')
    for role, actor in actors.items():
        if actor.get('role') != role or actor.get('type') != 'human' or actor.get('state') != 'active':
            raise ValueError('invalid fixture actor: ' + role)
        if role != 'candidate_author':
            grant = actor.get('mandate', {})
            if (grant.get('state') != 'current' or grant.get('target') != bind['target']
                    or not instant(grant.get('valid_from')) <= instant(registry.get('observed_at')) <= now < instant(grant.get('valid_until'))):
                raise ValueError('invalid fixture mandate: ' + role)
    pin_decision = registry.get('decision', {})
    if (len({actor['id'] for actor in actors.values()}) == 3
            or pin_decision.get('actor') != actors['pin_reviewer']['id']
            or pin_decision.get('status') != 'Approved' or pin_decision.get('state') != 'current'
            or pin_decision.get('subject') != 'fixture://crosswalk/sha256:' + ci['traceability_sha256']):
        raise ValueError('fixture role overlap or pin decision invalid')
    if (len(actor_ids) < 2 or not comp.get('reason', '').strip() or not comp.get('control', '').strip()
            or any(not isinstance(x, str) or not x.startswith('fixture://person/') or not x[len('fixture://person/'):].strip() for x in actor_ids)
            or registry.get('mode') != 'synthetic' or registry.get('state') != 'current'
            or registry.get('target') != bind['target'] or registry.get('crosswalk_sha256') != ci['traceability_sha256']
            or not instant(registry.get('observed_at')) <= confirmed <= now < instant(registry.get('expires_at'))
            or comp.get('target') != bind['target'] or comp.get('candidate_fingerprint') != fingerprint
            or comp.get('crosswalk_sha256') != ci['traceability_sha256']
            or not file('fixture/compensation-evidence.txt')
            or digest(file('fixture/compensation-evidence.txt')) != comp['evidence']['sha256']
            or confirm.get('compensation_sha256') != digest(canonical(comp_body))
            or confirm.get('target') != bind['target'] or confirm.get('candidate_fingerprint') != fingerprint
            or confirm.get('crosswalk_sha256') != ci['traceability_sha256']
            or confirm.get('status') != 'Accepted' or confirm.get('state') != 'current'
            or not confirmed <= now < instant(confirm.get('expires_at'))
            or owner.get('role') != 'risk_owner' or owner.get('type') != 'human'
            or owner.get('state') != 'active' or mandate.get('state') != 'current'
            or mandate.get('target') != bind['target']
            or not instant(mandate.get('valid_from')) <= confirmed <= now < instant(mandate.get('valid_until'))):
        raise ValueError('synthetic HITL or compensation evidence mismatch')
    trace = read('fixture/trace.json')
    g1 = read('dry/G1-preflight.json')
    g2 = read('dry/G2-summary.json')
    for item, path in (('prd', 'prd.md'), ('intent', 'G2-intent-approved.md'),
                       ('current_intent', 'G2-intent.md'), ('plan', 'G2-plan.md')):
        if trace[item]['sha256'] != digest(file('fixture/' + path)):
            raise ValueError('traceability document mismatch: ' + item)
    if (trace.get('target') != bind['target'] or trace.get('candidate_fingerprint') != fingerprint
            or g1.get('prd_sha256') != trace['prd']['sha256'] or g1.get('cases', {}).get('Both fields present, PM selectable') != 'Pass'
            or g1.get('live_preflight') != 'Not run' or g2.get('intent') != trace['intent']['id']
            or g2.get('plan') != trace['plan']['id'] or g2.get('check') is not True
            or g2.get('approved_intent_sha256') != trace['intent']['sha256'] or g2.get('plan_sha256') != trace['plan']['sha256']):
        raise ValueError('G1/G2 traceability scope mismatch')
    for key, component in (('artifact', 'build'), ('config', 'config'), ('corpus', 'corpus')):
        record = manifest_a[key]
        if record['sha256'] != hashes[component] or digest(file('dry/staging/' + record['path'])) != hashes[component]:
            raise ValueError('manifest A component mismatch: ' + key)
    for manifest, name in ((manifest_a, 'A'), (manifest_b, 'B')):
        body = {k: v for k, v in manifest.items() if k != 'fingerprint'}
        if (manifest.get('release') != name or manifest.get('environment') != 'local-dry-run'
                or digest(json.dumps(body, sort_keys=True).encode()) != manifest.get('fingerprint')):
            raise ValueError('manifest fingerprint mismatch: ' + name)
    suites = review.get('suites')
    if not isinstance(suites, list) or {x.get('suite') for x in suites} != {'rag', 'inference', 'harness'} or len(suites) != 3:
        raise ValueError('required synthetic suite reports missing')
    for row in suites:
        name = row['suite']
        suite_report = read('fixture/review/reports/' + name + '.json')
        capture = read('fixture/' + name + '-capture.json')
        if (row.get('status') != 'Pass' or row.get('fingerprint') != fingerprint
                or suite_report.get('status') != 'Pass' or suite_report.get('mode') != 'synthetic'
                or suite_report.get('target_fingerprint') != fingerprint
                or capture.get('mode') != 'synthetic' or capture.get('candidate', {}).get('fingerprint') != fingerprint
                or row.get('captures_sha256') != bind['captures'].get(name)
                or digest(file('fixture/' + name + '-capture.json')) != row['captures_sha256']
                or digest(file('fixture/review/reports/' + name + '.json')) != row.get('report_sha256')):
            raise ValueError('suite evidence mismatch: ' + name)
    def job(name):
        data = read('dry/' + name + '.json')
        if data.get('exit') != 0:
            raise ValueError('fixture job failed: ' + name)
        return json.loads(data['stdout'])
    for name, manifest in (('G4-A-start-deploy_fixture', manifest_a), ('G4-B-injected-deploy_fixture', manifest_b),
                           ('G4-A-restored-rollback_fixture', manifest_a)):
        row = job(name)
        if (row.get('active') != manifest['release'] or row.get('fingerprint') != manifest['fingerprint']
                or row.get('commit') != manifest['commit']):
            raise ValueError('A-B-A target mismatch: ' + name)
    first = read('dry/G4-A-start-acceptance.json')
    last = read('dry/G4-A-restored-acceptance.json')
    summary = read('dry/G4-summary.json')
    source_g5 = read('dry/G5-decision.json')
    roi = read('dry/G5-baseline-roi.json')
    if (first.get('fingerprint') != manifest_a['fingerprint'] or last.get('fingerprint') != manifest_a['fingerprint']
            or first.get('totals') != {'TEST-001': 20, 'TEST-002': 5, 'TEST-003': 1}
            or first.get('totals') != last.get('totals') or summary.get('same_A_manifest') is not True
            or [summary[k]['smoke'] for k in ('start_A', 'fault_B', 'restored_A')] != ['Pass', 'Fail', 'Pass']
            or source_g5.get('restored_A') != 'Pass for local recovery' or source_g5.get('failed_B') != 'No-Go'
            or source_g5.get('mismatched_B_evidence') != 'Hold'
            or source_g5.get('real_release_decision') != 'Not run'
            or roi.get('mode') != 'synthetic'
            or roi.get('scenarios', {}).get('base-limited-pilot', {}).get('verdict') != 'Go limited pilot'):
        raise ValueError('rollback or source G5 evidence mismatch')
    expected = {'mode': 'synthetic', 'target': bind['target'], 'source_commit': commit,
                'suite_candidate_fingerprint': fingerprint, 'rollback_target_manifest_fingerprint': manifest_a['fingerprint'],
                'manifest_a_sha256': digest(file('dry/G3-manifest-A.json')),
                'ci_review_sha256': digest(file('fixture/review/ci-review.json')),
                'rollback_summary_sha256': digest(file('dry/G4-summary.json')),
                'source_g5_sha256': digest(file('dry/G5-decision.json')),
                'roi_sha256': digest(file('dry/G5-baseline-roi.json')),
                'recommendation': 'Go limited pilot (synthetic)', 'actual_approval': 'Not run'}
    if decision != expected:
        raise ValueError('synthetic G5 decision does not bind all required evidence')
    return {'verdict': 'Ready for human review', 'mode': 'synthetic', 'packet_sha256': expected_packet_sha256,
            'suite_candidate_fingerprint': fingerprint, 'rollback_manifest_fingerprint': manifest_a['fingerprint'],
            'recommendation': decision['recommendation'], 'actual_approval': 'Not run',
            'limitation': 'Hashes and self-reported fixture events do not prove execution, independent provenance or human approval.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--expected-packet-sha256', required=True)
    args = p.parse_args()
    try:
        result = verify(args.root, args.expected_packet_sha256)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, json.JSONDecodeError) as exc:
        print(json.dumps({'verdict': 'Hold', 'error': str(exc), 'actual_approval': 'Not run'}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())

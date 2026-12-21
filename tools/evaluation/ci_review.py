"""Combine synthetic profile, catalog, binding and applicability reviews.

Hash matches do not prove source provenance, real execution or human authority.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import candidate_binding
import catalog
import consistency_check
import gate_check
import profile_assessment
import provenance
import approval_source
import traceability
import pin_registry
from eval_core import read_json
from run_selected import sha256, write_json


def verify_inventory(inventory, manifest, release, target, expected_catalog_hash):
    if not isinstance(inventory, dict) or type(inventory.get('schema_version')) is not int or inventory['schema_version'] != 1:
        raise ValueError('invalid applicability inventory')
    if inventory.get('target') != target or inventory.get('mode') != release.get('mode'):
        raise ValueError('applicability inventory target or mode mismatch')
    if inventory.get('active_profiles') != release.get('active_profiles'):
        raise ValueError('applicability inventory profiles mismatch')
    if not isinstance(inventory.get('source_ref'), str) or not inventory['source_ref'].strip():
        raise ValueError('applicability inventory source_ref missing')
    required, actual_hash = catalog.required_topics(release, expected_catalog_hash)
    if inventory.get('catalog_sha256') != actual_hash:
        raise ValueError('inventory catalog SHA-256 mismatch')
    ids = inventory.get('required_check_ids')
    if not isinstance(ids, list) or not all(isinstance(x, str) and x for x in ids) or len(ids) != len(set(ids)):
        raise ValueError('invalid required applicability check IDs')
    missing = required - set(ids)
    if missing:
        raise ValueError('catalog-required checks missing: ' + ', '.join(sorted(missing)))
    records = manifest.get('applicability')
    if not isinstance(records, list) or not all(isinstance(x, dict) and isinstance(x.get('id'), str) for x in records):
        raise ValueError('applicability records missing or malformed')
    actual = [x['id'] for x in records]
    if len(actual) != len(set(actual)) or set(actual) != set(ids):
        raise ValueError('applicability inventory and records do not match')


def run_ci(root, project, manifest, inventory_path, binding_path, expected_commit,
           expected_catalog_hash, output, reviewed_at=None, assessment_path='',
           provenance_path='', expected_provenance_policy_sha256='', approval_source_path='',
           authority_source_path='', expected_approval_policy_sha256='', traceability_path='',
           expected_traceability_sha256='', pin_registry_path='', expected_pin_registry_sha256='', require_pin_registry=False):
    root = root.resolve()
    if output.exists():
        raise ValueError('output directory must be new')
    profile = {'exit': 2, 'reason': 'project manifest missing or runner not started'}
    applicability = {'verdict': 'Hold', 'error': 'applicability review not run'}
    binding_review = {'verdict': 'Hold', 'error': 'candidate binding review not run'}
    profile_review = {'verdict': 'Hold', 'error': 'profile assessment not run'}
    provenance_review = {'verdict': 'Hold', 'error': 'provenance review not run'}
    approval_review = {'verdict': 'Hold', 'error': 'approval source review not run'}
    trace_review = {'verdict': 'Hold', 'error': 'traceability review not run'}
    pin_review = {'verdict': 'Not required', 'limitation': 'Legacy synthetic mode; no independently pinned registry'}
    provenance_hash = None
    approval_source_hash = authority_source_hash = None
    # Capture parseable local snapshots independently of gate ordering. A digest
    # identifies bytes observed here; it is not an authority or approval check.
    snapshots = {}
    for name, path in (('decision', approval_source_path), ('authority', authority_source_path)):
        if path:
            try:
                snapshots[name] = read_json(consistency_check.local_file(root, path))
            except (OSError, ValueError, TypeError, RecursionError):
                pass  # Approval remains Hold if either input cannot be read.
    if 'decision' in snapshots:
        approval_source_hash = snapshots['decision'][1]
    if 'authority' in snapshots:
        authority_source_hash = snapshots['authority'][1]
    assessment_hash = None
    input_hash = inventory_hash = binding_hash = target = mode = None
    if project:
        cmd = [sys.executable, '-B', str(HERE / 'run_selected.py'), '--project', project, '--output', str(output)]
        if manifest:
            try:
                manifest_file = consistency_check.local_file(root, manifest)
                cmd.extend(['--applicability-manifest', str(manifest_file)])
            except (OSError, ValueError):
                pass  # applicability check below reports Hold
        if reviewed_at:
            cmd.extend(['--at', reviewed_at])
        completed = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        profile = {'exit': completed.returncode if completed.returncode in (0, 2, 3) else 2,
                   'reason': 'profile runner completed' if completed.returncode in (0, 2, 3) else 'unexpected runner exit'}
    output.mkdir(parents=True, exist_ok=True)
    report = release = packet = doc = None
    try:
        report, _ = read_json(output / 'review.json')
        release, _ = read_json(output / 'release-target.json')
        target, _ = read_json(output / 'gate-target.json')
        mode = release.get('mode')
        if mode != 'synthetic':
            raise ValueError('offline CI cannot verify live source or approval; separate official review required')
        if report.get('target') != target:
            raise ValueError('profile and target do not match')
    except (OSError, ValueError, TypeError, RecursionError) as error:
        common_error = str(error)
    else:
        common_error = None
    try:
        if common_error:
            raise ValueError(common_error)
        if not assessment_path:
            raise ValueError('complete profile assessment required')
        assessment, assessment_hash = read_json(root / assessment_path)
        profile_review = profile_assessment.assess(release, target, assessment)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        profile_review = {'verdict': 'Hold', 'error': str(error)}
    try:
        if common_error:
            raise ValueError(common_error)
        if not manifest or not inventory_path:
            raise ValueError('consistency manifest and applicability inventory are required')
        packet, _ = read_json(output / 'input-gate-evidence.json')
        doc, input_hash = read_json(root / manifest)
        inventory, inventory_hash = read_json(root / inventory_path)
        verify_inventory(inventory, doc, release, target, expected_catalog_hash)
        now = gate_check.instant(reviewed_at) if reviewed_at else datetime.now(timezone.utc)
        applicability = consistency_check.assess(root, doc, 'evaluate', mode, target, packet, now, True)
    except (OSError, ValueError, TypeError, RecursionError) as error:
        applicability = {'verdict': 'Hold', 'error': str(error)}
    try:
        if common_error:
            raise ValueError(common_error)
        if not binding_path:
            raise ValueError('candidate binding is required')
        binding, binding_hash = read_json(root / binding_path)
        binding_review = candidate_binding.verify(root, binding, expected_commit, target, release, project, report)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        binding_review = {'verdict': 'Hold', 'error': str(error)}
    try:
        if binding_review.get('verdict') != 'Ready for review':
            raise ValueError('binding must be ready before provenance can be evaluated')
        if not provenance_path:
            raise ValueError('synthetic provenance packet required')
        prov_file = consistency_check.local_file(root, provenance_path)
        prov_packet, provenance_hash = read_json(prov_file)
        provenance_review = provenance.verify(root, prov_packet, binding, target, expected_commit,
                                               expected_provenance_policy_sha256, reviewed_at)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        provenance_review = {'verdict': 'Hold', 'error': str(error)}
    pin_enforced = bool(require_pin_registry or pin_registry_path or expected_pin_registry_sha256)
    if pin_enforced:
        try:
            if binding_review.get('verdict') != 'Ready for review':
                raise ValueError('binding must be ready before pin registry review')
            pin_review = pin_registry.verify(root, pin_registry_path, expected_pin_registry_sha256,
                                             target, binding['candidate_fingerprint'], reviewed_at)
            expected_traceability_sha256 = pin_review['crosswalk_sha256']
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
            pin_review = {'verdict': 'Hold', 'error': str(error)}
    try:
        if pin_enforced and pin_review.get('verdict') != 'Ready for review':
            raise ValueError('independent pin registry must be ready before traceability review')
        if binding_review.get('verdict') != 'Ready for review':
            raise ValueError('binding must be ready before traceability review')
        if not traceability_path:raise ValueError('synthetic traceability crosswalk required')
        trace_review=traceability.verify(root,traceability_path,expected_traceability_sha256,target,binding['candidate_fingerprint'])
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        trace_review={'verdict':'Hold','error':str(error)}
    try:
        if binding_review.get('verdict') != 'Ready for review':
            raise ValueError('binding must be ready before approval source review')
        if trace_review.get('verdict') != 'Ready for review':
            raise ValueError('traceability must be ready before approval source review')
        if not approval_source_path or not authority_source_path:
            raise ValueError('synthetic approval and authority snapshots required')
        if 'decision' not in snapshots or 'authority' not in snapshots:
            raise ValueError('synthetic approval or authority snapshot unreadable or malformed')
        decisions = snapshots['decision'][0]
        authority = snapshots['authority'][0]
        approval_review = approval_source.verify(decisions, authority, doc, target, binding['candidate_fingerprint'],
                                                 expected_approval_policy_sha256, trace_review['subjects'], reviewed_at)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        approval_review = {'verdict': 'Hold', 'error': str(error)}
    write_json(output / 'applicability-review.json', applicability)
    write_json(output / 'binding-review.json', binding_review)
    write_json(output / 'profile-assessment-review.json', profile_review)
    write_json(output / 'provenance-review.json', provenance_review)
    write_json(output / 'approval-source-review.json', approval_review)
    write_json(output / 'traceability-review.json', trace_review)
    write_json(output / 'pin-registry-review.json', pin_review)
    # A failure can only be attributed to this candidate once binding is verified.
    bound = (binding_review['verdict'] == 'Ready for review'
             and provenance_review['verdict'] == 'Ready for review')
    no_go = bound and (profile['exit'] == 3 or applicability['verdict'] == 'No-Go')
    ready = (bound and profile['exit'] == 0 and applicability['verdict'] == 'Ready for review'
             and profile_review['verdict'] == 'Ready for review'
             and approval_review['verdict'] == 'Ready for human review')
    verdict = 'No-Go' if no_go else 'Pass' if ready else 'Hold'
    if isinstance(report, dict):
        # A profile-only G4 result is not eligible when binding or applicable checks are incomplete.
        if (not bound or applicability['verdict'] != 'Ready for review' or profile_review['verdict'] != 'Ready for review'
                or approval_review['verdict'] != 'Ready for human review'):
            if not (bound and report.get('g4_review', {}).get('verdict') == 'No-Go'):
                report['g4_review']['verdict'] = 'Hold'
                report['g4_review']['note'] = 'Combined G4 held by candidate binding or applicability.'
        report['ci_combined_verdict'] = verdict
        report['go_no_go']['recommendation'] = (
            report['go_no_go']['recommendation'] if verdict == 'Pass' else verdict)
        report['go_no_go']['note'] = 'CI combined result; no real release approval is granted.'
        (output / 'review.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    summary = {'schema_version': 2, 'verdict': verdict, 'profile_exit': profile['exit'],
               'profile_reason': profile['reason'], 'applicability_verdict': applicability['verdict'],
               'binding_verdict': binding_review['verdict'], 'profile_assessment_verdict': profile_review['verdict'],
               'provenance_verdict': provenance_review['verdict'], 'provenance_sha256': provenance_hash,
               'provenance_policy_sha256': expected_provenance_policy_sha256 or None,
               'provenance_report_sha256': sha256((output / 'provenance-review.json').read_bytes()),
               'approval_source_verdict': approval_review['verdict'],
               'approval_source_sha256': approval_source_hash, 'authority_source_sha256': authority_source_hash,
               'approval_policy_sha256': expected_approval_policy_sha256 or None,
               'approval_source_report_sha256': sha256((output / 'approval-source-review.json').read_bytes()),
               'pin_registry_verdict': pin_review['verdict'],
               'pin_registry_sha256': expected_pin_registry_sha256 or None,
               'pin_registry_report_sha256': sha256((output / 'pin-registry-review.json').read_bytes()),
               'traceability_verdict':trace_review['verdict'],
               'traceability_sha256':expected_traceability_sha256 or None,
               'traceability_report_sha256':sha256((output / 'traceability-review.json').read_bytes()),
               'profile_assessment_sha256': assessment_hash,
               'profile_assessment_report_sha256': sha256((output / 'profile-assessment-review.json').read_bytes()),
               'catalog_sha256': expected_catalog_hash or None,
               'applicability_manifest_sha256': input_hash, 'applicability_inventory_sha256': inventory_hash,
               'candidate_binding_sha256': binding_hash, 'target': target, 'mode': mode,
               'profile_report_sha256': sha256((output / 'review.json').read_bytes()) if (output / 'review.json').exists() else None,
               'applicability_report_sha256': sha256((output / 'applicability-review.json').read_bytes()),
               'binding_report_sha256': sha256((output / 'binding-review.json').read_bytes()),
               'ci_runner_sha256': sha256(Path(__file__).read_bytes()),
               'consistency_validator_sha256': sha256(Path(consistency_check.__file__).read_bytes()),
               'actual_release_approval': 'Not run',
               'limitation': 'Synthetic structural review only; verify catalog completeness, provenance, candidate execution and human authority independently.'}
    write_json(output / 'ci-review.json', summary)
    review_path = output / 'REVIEW.md'
    review_path.write_text(f'# Review CI gabungan\n\n**{verdict}** · Profil: {profile_review["verdict"]} · Applicability: {applicability["verdict"]} · Binding: {binding_review["verdict"]} · Provenance: {provenance_review["verdict"]} · Traceability: {trace_review["verdict"]} · Approval: {approval_review["verdict"]}.\n\nLihat ci-review.json dan review.json untuk detail. Approval rilis aktual Not run.\n', encoding='utf-8')
    return {'Pass': 0, 'Hold': 2, 'No-Go': 3}[verdict]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--project', default='')
    parser.add_argument('--manifest', default='')
    parser.add_argument('--inventory', default='')
    parser.add_argument('--binding', default='')
    parser.add_argument('--assessment', default='')
    parser.add_argument('--provenance', default='')
    parser.add_argument('--expected-provenance-policy-sha256', default='')
    parser.add_argument('--approval-source', default='')
    parser.add_argument('--authority-source', default='')
    parser.add_argument('--expected-approval-policy-sha256', default='')
    parser.add_argument('--traceability', default='')
    parser.add_argument('--expected-traceability-sha256', default='')
    parser.add_argument('--pin-registry', default='')
    parser.add_argument('--expected-pin-registry-sha256', default='')
    parser.add_argument('--require-pin-registry', action='store_true')
    parser.add_argument('--expected-commit', default='')
    parser.add_argument('--expected-catalog-sha256', default='')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--at', help='fixed clock for synthetic fixtures only')
    args = parser.parse_args()
    try:
        return run_ci(args.root, args.project, args.manifest, args.inventory, args.binding,
                      args.expected_commit, args.expected_catalog_sha256, args.output, args.at, args.assessment,
                      args.provenance, args.expected_provenance_policy_sha256, args.approval_source,
                      args.authority_source, args.expected_approval_policy_sha256, args.traceability,
                      args.expected_traceability_sha256, args.pin_registry,
                      args.expected_pin_registry_sha256, args.require_pin_registry)
    except (OSError, ValueError, TypeError) as exc:
        print('CI review Hold:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

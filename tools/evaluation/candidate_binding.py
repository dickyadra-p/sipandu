"""Verify synthetic candidate binding against independent local inputs.

Hashes prove consistency of supplied bytes, not provenance or genuine execution.
Live use remains blocked until a trusted source adapter verifies its attestations.
"""
import re
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from consistency_check import local_file
from eval_core import read_json
from run_selected import canonical, sha256


def identity(source_commit, component_hashes):
    return sha256(canonical({'schema_version': 1, 'source_commit': source_commit, 'components': component_hashes}))


def verify(root, binding, expected_commit, target, release, project_path, report):
    if not isinstance(binding, dict) or type(binding.get('schema_version')) is not int or binding['schema_version'] != 1:
        raise ValueError('invalid candidate binding schema')
    if binding.get('mode') != 'synthetic' or release.get('mode') != 'synthetic':
        raise ValueError('binding verification supports synthetic mode only')
    if binding.get('target') != target:
        raise ValueError('candidate binding target mismatch')
    if not isinstance(expected_commit, str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', expected_commit):
        raise ValueError('independent source commit required')
    if binding.get('source_commit') != expected_commit:
        raise ValueError('candidate source commit mismatch')
    if not isinstance(binding.get('source_ref'), str) or not binding['source_ref'].startswith('fixture://'):
        raise ValueError('synthetic binding source reference required')
    components = binding.get('components')
    if not isinstance(components, dict):
        raise ValueError('candidate components missing')
    suites = release.get('required_suites', {})
    profiles = release.get('active_profiles', [])
    required = {'build', 'config'}
    if 'rag' in suites or 'PROF-RAG' in profiles:
        required.add('corpus')
    if 'inference' in suites or 'ml_dl' in suites or 'PROF-GEN' in profiles:
        required.add('model')
    if 'PROF-GEN' in profiles:
        required.add('prompt')
    if 'harness' in suites:
        required.add('harness')
    if 'ml_dl' in suites:
        required.add('dataset')
    if 'action' in suites or 'agentic' in suites or 'PROF-ACTION' in profiles:
        required.add('tools-policy')
    if not required.issubset(components):
        raise ValueError('candidate component missing: ' + ', '.join(sorted(required-set(components))))
    hashes = {}
    for name, item in components.items():
        if not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', name) or not isinstance(item, dict):
            raise ValueError('invalid component')
        digest = item.get('sha256')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise ValueError('invalid component hash: ' + name)
        path = local_file(root.resolve(), item.get('path'))
        if sha256(path.read_bytes()) != digest:
            raise ValueError('component hash mismatch: ' + name)
        hashes[name] = digest
    candidate = identity(expected_commit, hashes)
    if binding.get('candidate_fingerprint') != candidate:
        raise ValueError('candidate identity mismatch')
    project_file = (root / project_path).resolve(strict=True)
    if not project_file.is_file() or not project_file.is_relative_to(root.resolve()):
        raise ValueError('project manifest outside project root')
    project, _ = read_json(project_file)
    if not isinstance(project, dict):
        raise ValueError('invalid project manifest')
    inputs = project.get('inputs')
    captures = binding.get('captures')
    if not isinstance(inputs, dict) or not isinstance(captures, dict) or set(captures) != set(suites):
        raise ValueError('candidate capture bindings incomplete')
    suite_rows = report.get('suites', []) if isinstance(report, dict) else []
    if not isinstance(suite_rows, list):
        raise ValueError('profile report suite list invalid')
    rows = {row['suite']: row for row in suite_rows if isinstance(row, dict) and 'suite' in row}
    if len(rows) != len(suite_rows) or set(rows) != set(suites):
        raise ValueError('profile report suite mismatch')
    for name, settings in suites.items():
        if settings.get('fingerprint') != candidate:
            raise ValueError('suite candidate fingerprint mismatch: ' + name)
        entry = inputs.get(name)
        if not isinstance(entry, dict) or not isinstance(entry.get('captures'), str):
            raise ValueError('capture missing: ' + name)
        # Project paths may use ../; resolve and constrain to the project root.
        path = (project_file.parent / entry['captures']).resolve(strict=True)
        if not path.is_file() or not path.is_relative_to(root.resolve()):
            raise ValueError('capture outside project root: ' + name)
        capture, actual_hash = read_json(path)
        if captures.get(name) != actual_hash or entry.get('captures_sha256') != actual_hash or rows[name].get('captures_sha256') != actual_hash:
            raise ValueError('capture hash mismatch: ' + name)
        if (not isinstance(capture, dict) or capture.get('mode') != 'synthetic'
                or not isinstance(capture.get('candidate'), dict)
                or capture['candidate'].get('fingerprint') != candidate):
            raise ValueError('capture candidate mismatch: ' + name)
    return {'verdict':'Ready for review','mode':'synthetic','target':target,
            'source_commit':expected_commit,'candidate_fingerprint':candidate,
            'component_hashes':hashes,'captures':captures,
            'limitation':'Structural hashes only; verify provenance and actual execution in a trusted source.'}

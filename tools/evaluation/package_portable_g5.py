"""Package one synthetic onboarding review and rollback into portable evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

from verify_portable_g5 import verify


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe_relative(value):
    p = Path(value)
    if p.is_absolute() or '..' in p.parts or not p.parts:
        raise ValueError('invalid source path')
    return p


def create(dry_run, fixture_zip, output):
    dry_run = dry_run.resolve(strict=True)
    output = output.resolve()
    if output.exists() or output == dry_run or output.is_relative_to(dry_run):
        raise ValueError('output must be new and outside the dry-run directory')
    output.mkdir(parents=True)
    def write(path, data):
        target = output / safe_relative(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    def read(path):
        return json.loads((output / path).read_text())
    fixture_files = ['binding.json', 'pin.json', 'trace.json', 'prd.md', 'G2-intent-approved.md',
                     'G2-intent.md', 'G2-plan.md', 'compensation-evidence.txt', 'review/review.json',
                     'review/ci-review.json', 'review/pin-registry-review.json']
    with zipfile.ZipFile(fixture_zip) as archive:
        infos = archive.infolist()
        if len({i.filename for i in infos}) != len(infos):
            raise ValueError('duplicate archive paths')
        binding = json.loads(archive.read('binding.json'))
        for name in binding['components']:
            if not re.fullmatch(r'[a-z][a-z0-9-]*', name):
                raise ValueError('invalid component name')
            fixture_files.append('component-' + name + '.txt')
        for suite in ('rag', 'inference', 'harness'):
            fixture_files += [suite + '-capture.json', 'review/reports/' + suite + '.json']
        for name in fixture_files:
            info = archive.getinfo(name)
            if info.file_size > 100_000_000 or info.is_dir() or ((info.external_attr >> 16) & 0o170000) == 0o120000:
                raise ValueError('invalid fixture archive member')
            write('fixture/' + name, archive.read(info))
    evidence_names = ['G1-preflight', 'G2-summary', 'G3-manifest-A', 'G3-manifest-B',
                      'G4-A-start-deploy_fixture', 'G4-B-injected-deploy_fixture',
                      'G4-A-restored-rollback_fixture', 'G4-A-start-acceptance',
                      'G4-A-restored-acceptance', 'G4-summary', 'G5-decision', 'G5-baseline-roi']
    for name in evidence_names:
        write('dry/' + name + '.json', (dry_run / 'evidence' / (name + '.json')).read_bytes())
    manifest = read('dry/G3-manifest-A.json')
    stage = (dry_run / 'local-staging').resolve(strict=True)
    for key in ('artifact', 'config', 'corpus'):
        rel = safe_relative(manifest[key]['path'])
        source = (stage / rel).resolve(strict=True)
        if not source.is_relative_to(stage) or not source.is_file():
            raise ValueError('staging component outside fixture')
        write('dry/staging/' + rel.as_posix(), source.read_bytes())
    ci = read('fixture/review/ci-review.json')
    decision = {'mode': 'synthetic', 'target': binding['target'], 'source_commit': binding['source_commit'],
                'suite_candidate_fingerprint': binding['candidate_fingerprint'],
                'rollback_target_manifest_fingerprint': manifest['fingerprint'],
                'manifest_a_sha256': sha((output / 'dry/G3-manifest-A.json').read_bytes()),
                'ci_review_sha256': sha((output / 'fixture/review/ci-review.json').read_bytes()),
                'rollback_summary_sha256': sha((output / 'dry/G4-summary.json').read_bytes()),
                'source_g5_sha256': sha((output / 'dry/G5-decision.json').read_bytes()),
                'roi_sha256': sha((output / 'dry/G5-baseline-roi.json').read_bytes()),
                'recommendation': 'Go limited pilot (synthetic)', 'actual_approval': 'Not run'}
    if ci.get('verdict') != 'Pass':
        raise ValueError('only passing synthetic fixture can form a pilot recommendation')
    write('decision.json', (json.dumps(decision, indent=2) + '\n').encode())
    inventory = {p.relative_to(output).as_posix(): sha(p.read_bytes()) for p in sorted(output.rglob('*')) if p.is_file()}
    packet = {'schema_version': 1, 'mode': 'synthetic', 'files': inventory}
    write('packet.json', (json.dumps(packet, indent=2, sort_keys=True) + '\n').encode())
    packet_hash = sha((output / 'packet.json').read_bytes())
    result = verify(output, packet_hash)
    return {'packet_sha256': packet_hash, 'result': result}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run', type=Path, required=True)
    p.add_argument('--fixture-zip', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    try:
        print(json.dumps(create(a.dry_run, a.fixture_zip, a.output), indent=2))
    except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile) as exc:
        print(json.dumps({'verdict': 'Hold', 'error': str(exc)}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

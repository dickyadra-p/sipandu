"""Create a deterministic synthetic pin registry snapshot for offline tests only."""
import argparse
import json
from pathlib import Path
from eval_core import read_json
from run_selected import sha256, write_json


def prepare(root, binding_path, trace_path, output):
    root = root.resolve()
    binding_path, trace_path, output = (p.resolve() for p in (binding_path, trace_path, output))
    if any(not p.is_relative_to(root) for p in (binding_path, trace_path, output)) or output.exists():
        raise ValueError('synthetic inputs and new output must be within root')
    binding, _ = read_json(binding_path)
    trace, digest = read_json(trace_path)
    if (binding.get('mode') != 'synthetic' or trace.get('mode') != 'synthetic'
            or trace.get('target') != binding.get('target')
            or trace.get('candidate_fingerprint') != binding.get('candidate_fingerprint')):
        raise ValueError('synthetic binding and crosswalk required')
    target = binding['target']
    actors = {}
    for role in ('candidate_author', 'pin_publisher', 'pin_reviewer'):
        actor = {'id': 'fixture://person/' + role, 'role': role, 'type': 'human', 'state': 'active'}
        if role != 'candidate_author':
            actor['mandate'] = {'state': 'current', 'target': target,
                                'valid_from': '2020-01-01T00:00:00Z', 'valid_until': '2100-01-01T00:00:00Z'}
        actors[role] = actor
    record = {'schema_version': 1, 'mode': 'synthetic', 'source_ref': 'fixture://independent-pin-registry/v1',
              'state': 'current', 'observed_at': '2020-01-01T00:00:00Z', 'expires_at': '2100-01-01T00:00:00Z',
              'target': target, 'candidate_fingerprint': binding['candidate_fingerprint'],
              'crosswalk_sha256': digest, 'actors': actors,
              'decision': {'actor': actors['pin_reviewer']['id'], 'status': 'Approved', 'state': 'current',
                           'subject': 'fixture://crosswalk/sha256:' + digest}}
    write_json(output, record)
    return {'registry_sha256': sha256(output.read_bytes()), 'crosswalk_sha256': digest,
            'limitation': 'Self-reported synthetic fixture, not an independent authority'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'binding', 'trace', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, args.binding, args.trace, args.output), indent=2))

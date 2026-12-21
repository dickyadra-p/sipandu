"""Validate synthetic provenance claims; never establishes real source authenticity."""
from datetime import datetime, timezone
import re
from pathlib import Path

from eval_core import read_json
from run_selected import sha256
from consistency_check import local_file
from gate_check import instant

POLICY_PATH = Path(__file__).with_name('provenance_policy.synthetic.json')


def verify(root, packet, binding, target, expected_commit, expected_policy_sha256, reviewed_at=None):
    policy, policy_hash = read_json(POLICY_PATH)
    if not isinstance(expected_policy_sha256, str) or not re.fullmatch(r'[a-f0-9]{64}', expected_policy_sha256) or policy_hash != expected_policy_sha256:
        raise ValueError('independent synthetic provenance policy hash mismatch')
    if not isinstance(policy, dict) or policy.get('schema_version') != 1 or policy.get('mode') != 'synthetic':
        raise ValueError('unsupported synthetic provenance policy')
    if not isinstance(packet, dict) or type(packet.get('schema_version')) is not int or packet['schema_version'] != 1 or packet.get('mode') != 'synthetic':
        raise ValueError('synthetic provenance packet required')
    if not isinstance(binding, dict) or binding.get('mode') != 'synthetic' or binding.get('target') != target:
        raise ValueError('candidate binding mode or target mismatch')
    source, build, capture, observed = (packet.get(x) for x in ('source','build','capture','target_observation'))
    if not all(isinstance(x, dict) for x in (source, build, capture, observed)):
        raise ValueError('source, build, capture and target receipts required')
    def allowed(receipt, key, policy_key):
        actor = receipt.get(key); permitted = policy.get(policy_key)
        if not isinstance(permitted, list) or not permitted or any(not isinstance(x,str) or not x.startswith('fixture://') for x in permitted):
            raise ValueError('invalid synthetic provenance policy identities')
        if not isinstance(actor,str) or actor not in permitted:
            raise ValueError('unrecognized synthetic provenance identity: ' + key)
    allowed(source,'source_ref','allowed_sources')
    allowed(build,'builder','allowed_builders')
    allowed(capture,'runner','allowed_capture_runners')
    allowed(observed,'observer','allowed_target_observers')
    now = instant(reviewed_at) if reviewed_at else datetime.now(timezone.utc)
    max_age = policy.get('max_age_seconds')
    if type(max_age) is not int or max_age <= 0:
        raise ValueError('invalid synthetic provenance freshness policy')
    times=[]
    for name, receipt in [('source',source),('build',build),('capture',capture),('target',observed)]:
        if receipt.get('state') != 'current':raise ValueError(name + ' receipt is not current')
        seen, expiry = instant(receipt.get('observed_at')), instant(receipt.get('expires_at'))
        if not seen <= now < expiry or (now-seen).total_seconds() > max_age:
            raise ValueError(name + ' receipt expired, stale or future')
        times.append(seen)
    if times != sorted(times):raise ValueError('provenance event order mismatch')
    if source.get('commit') != expected_commit or binding.get('source_commit') != expected_commit:
        raise ValueError('source commit mismatch')
    source_file = local_file(root.resolve(), source.get('snapshot_path'))
    snapshot_hash = sha256(source_file.read_bytes())
    if source.get('snapshot_sha256') != snapshot_hash or build.get('source_snapshot_sha256') != snapshot_hash or build.get('source_commit') != expected_commit:
        raise ValueError('source snapshot or build source mismatch')
    components=binding.get('components')
    if not isinstance(components,dict):raise ValueError('binding components missing')
    material_hashes={k:v.get('sha256') for k,v in components.items() if isinstance(v,dict)}
    if set(material_hashes)!=set(components) or 'build' not in material_hashes or 'config' not in material_hashes:
        raise ValueError('binding material hashes invalid')
    # Bytes are independently checked by candidate_binding before this validator is accepted.
    if build.get('materials') != material_hashes or build.get('artifact_sha256') != material_hashes['build']:
        raise ValueError('build output or material mismatch')
    build_id=build.get('build_id')
    if not isinstance(build_id,str) or not build_id.startswith('fixture://build/'):
        raise ValueError('synthetic build ID required')
    candidate=binding.get('candidate_fingerprint')
    if (capture.get('build_id') != build_id or capture.get('artifact_sha256') != material_hashes['build']
            or capture.get('candidate_fingerprint') != candidate or capture.get('capture_sha256') != binding.get('captures')):
        raise ValueError('capture receipt does not match build or candidate')
    if (observed.get('build_id') != build_id or observed.get('artifact_sha256') != material_hashes['build']
            or observed.get('candidate_fingerprint') != candidate or observed.get('materials') != material_hashes
            or observed.get('target') != target):
        raise ValueError('observed target does not match candidate, materials or target')
    return {'verdict':'Ready for review', 'mode':'synthetic', 'target':target,
            'source_commit':expected_commit, 'candidate_fingerprint':candidate,
            'source_snapshot_sha256':snapshot_hash, 'build_id':build_id,
            'artifact_sha256':material_hashes['build'], 'capture_sha256':binding['captures'],
            'receipt_summary': {name: {'identity':receipt[identity], 'state':receipt['state'],
                'observed_at':receipt['observed_at'], 'expires_at':receipt['expires_at']}
                for name,receipt,identity in [('source',source,'source_ref'),('build',build,'builder'),
                    ('capture',capture,'runner'),('target',observed,'observer')]},
            'policy_sha256':policy_hash, 'actual_provenance_verification':'Not run',
            'limitation':'Synthetic claims are self-reported; no real identity, provenance or execution is verified.'}

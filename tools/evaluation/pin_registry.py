"""Validate an independently pinned, self-reported synthetic pin registry snapshot.

This verifies fixture consistency only; it cannot authenticate people or sources.
"""
from datetime import datetime, timezone
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from consistency_check import local_file
from gate_check import instant
from eval_core import read_json


def verify(root, path, expected_sha256, target, candidate, reviewed_at=None):
    if not isinstance(expected_sha256, str) or not re.fullmatch(r'[a-f0-9]{64}', expected_sha256):
        raise ValueError('independent pin registry SHA-256 required')
    data, actual = read_json(local_file(root.resolve(), path))
    if actual != expected_sha256:
        raise ValueError('pin registry SHA-256 mismatch')
    if (not isinstance(data, dict) or type(data.get('schema_version')) is not int or data['schema_version'] != 1
            or data.get('mode') != 'synthetic' or data.get('source_ref') != 'fixture://independent-pin-registry/v1'
            or data.get('state') != 'current' or data.get('target') != target
            or data.get('candidate_fingerprint') != candidate):
        raise ValueError('pin registry identity, state, target or candidate mismatch')
    digest = data.get('crosswalk_sha256')
    if not isinstance(digest, str) or not re.fullmatch(r'[a-f0-9]{64}', digest):
        raise ValueError('pin registry crosswalk SHA-256 invalid')
    now = instant(reviewed_at) if reviewed_at else datetime.now(timezone.utc)
    observed, expires = instant(data.get('observed_at')), instant(data.get('expires_at'))
    if not observed <= now < expires:
        raise ValueError('pin registry expired or not yet valid')
    actors = data.get('actors')
    if not isinstance(actors, dict) or set(actors) != {'candidate_author', 'pin_publisher', 'pin_reviewer'}:
        raise ValueError('three fixture role assertions required')
    names = []
    for role, actor in actors.items():
        if (not isinstance(actor, dict) or actor.get('role') != role or actor.get('type') != 'human'
                or actor.get('state') != 'active' or not isinstance(actor.get('id'), str)
                or not actor['id'].startswith('fixture://person/')):
            raise ValueError('invalid fixture actor: ' + role)
        names.append(actor['id'])
    if len(set(names)) != 3:
        raise ValueError('candidate author, publisher and reviewer must differ')
    for role in ('pin_publisher', 'pin_reviewer'):
        grant = actors[role].get('mandate')
        if (not isinstance(grant, dict) or grant.get('state') != 'current' or grant.get('target') != target
                or not instant(grant.get('valid_from')) <= observed <= now < instant(grant.get('valid_until'))):
            raise ValueError('missing, revoked or expired fixture mandate: ' + role)
    decision = data.get('decision')
    if (not isinstance(decision, dict) or decision.get('actor') != actors['pin_reviewer']['id']
            or decision.get('status') != 'Approved' or decision.get('state') != 'current'
            or decision.get('subject') != 'fixture://crosswalk/sha256:' + digest):
        raise ValueError('fixture approval is missing, revoked or mismatched')
    return {'verdict': 'Ready for review', 'mode': 'synthetic', 'registry_sha256': actual,
            'crosswalk_sha256': digest, 'candidate_fingerprint': candidate, 'target': target,
            'actual_approval': 'Not run', 'limitation': 'Self-reported fixture roles; no real identity, mandate or source verified.'}

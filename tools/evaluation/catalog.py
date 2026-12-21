"""Versioned minimum topic seed; policy review remains a human responsibility."""
from pathlib import Path
import re
from eval_core import read_json
from run_selected import PROFILES, SUITES

PATH = Path(__file__).with_name('profile_catalog.v1.json')


def required_topics(release, expected_hash):
    data, actual_hash = read_json(PATH)
    if not isinstance(expected_hash, str) or not re.fullmatch(r'[0-9a-f]{64}', expected_hash):
        raise ValueError('independent catalog SHA-256 required')
    if actual_hash != expected_hash:
        raise ValueError('catalog SHA-256 mismatch')
    if not isinstance(data, dict) or type(data.get('schema_version')) is not int or data['schema_version'] != 1 or data.get('status') != 'provisional-review-required':
        raise ValueError('unsupported catalog')
    profiles, overlays = data.get('profiles'), data.get('overlays')
    if not isinstance(profiles, dict) or set(profiles) != set(PROFILES) or not isinstance(overlays, dict) or set(overlays) - set(SUITES):
        raise ValueError('invalid catalog profiles or overlays')
    all_ids = set()
    for name, topics in list(profiles.items()) + list(overlays.items()):
        if not isinstance(topics, list) or not topics:
            raise ValueError('empty catalog section: ' + name)
        for row in topics:
            if not isinstance(row, list) or len(row) != 2 or not all(isinstance(x, str) and x.strip() for x in row):
                raise ValueError('invalid catalog topic')
            ident = row[0]
            if ident in all_ids or not re.fullmatch(r'[A-Z][A-Z0-9-]*', ident):
                raise ValueError('duplicate or malformed catalog ID')
            all_ids.add(ident)
    active, suites = release.get('active_profiles'), release.get('required_suites')
    if not isinstance(active, list) or any(not isinstance(x, str) for x in active) or len(active) != len(set(active)) or set(active) - set(PROFILES):
        raise ValueError('invalid active profiles')
    if not isinstance(suites, dict) or not suites or set(suites) - set(SUITES):
        raise ValueError('invalid selected suites')
    required = {f'CTRL-{i:02}' for i in range(1, 7)}
    for name in active:
        required.update(row[0] for row in profiles[name])
    for name in suites:
        required.update(row[0] for row in overlays.get(name, []))
    return required, actual_hash

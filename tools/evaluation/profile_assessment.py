"""Validate complete synthetic profile and action-behavior assessments for CI."""
from profile_mapper import PROFILES, propose


def assess(release, target, assessment):
    if not isinstance(assessment, dict) or assessment.get('mode') != 'synthetic':
        raise ValueError('synthetic profile assessment required')
    if assessment.get('target') != target:
        raise ValueError('profile assessment target mismatch')
    profiles = assessment.get('profiles')
    if not isinstance(profiles, dict) or set(profiles) != set(PROFILES):
        raise ValueError('assessment must contain exactly all profiles')
    proposal = propose(release, assessment)
    issues = list(proposal['issues'])
    behavior = assessment.get('action_behavior')
    if not isinstance(behavior, dict):
        issues.append('action behavior assessment missing')
        behavior = {}
    kind = behavior.get('kind')
    refs = behavior.get('source_refs')
    if kind not in ('none', 'deterministic', 'agentic', 'mixed'):
        issues.append('action behavior unknown or invalid')
    if not isinstance(behavior.get('reason'), str) or not behavior['reason'].strip():
        issues.append('action behavior reason missing')
    if not isinstance(refs, list) or not refs or any(not isinstance(r, str) or not r.startswith('fixture://') for r in refs):
        issues.append('action behavior fixture source missing')
    for name, record in profiles.items():
        if isinstance(record, dict) and isinstance(record.get('source_refs'), list):
            if any(not isinstance(ref, str) or not ref.startswith('fixture://') for ref in record['source_refs']):
                issues.append(name + ': synthetic fixture source required')
    action_state = profiles.get('PROF-ACTION', {}).get('state') if isinstance(profiles.get('PROF-ACTION'), dict) else None
    if (action_state == 'triggered') != (kind in ('deterministic', 'agentic', 'mixed')):
        issues.append('action behavior conflicts with action profile')
    suites = set(release.get('required_suites', {}))
    expected = {'none': set(), 'deterministic': {'action'}, 'agentic': {'agentic'},
                'mixed': {'action', 'agentic'}}.get(kind)
    if expected is not None and (suites & {'action', 'agentic'}) != expected:
        issues.append('action behavior and selected action suites mismatch')
    return {'verdict': 'Hold' if issues else 'Ready for review', 'issues': issues,
            'mode': 'synthetic', 'target': target, 'action_behavior': kind,
            'actual_approval': 'Not run',
            'limitation': 'Self-declared fixture assessment; source truth and human authority are not verified.'}

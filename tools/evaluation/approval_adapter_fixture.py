"""Mock source-adapter contract, synthetic only; never grants live approval."""
from datetime import datetime
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from gate_check import instant


def assess(request, snapshot, now):
    if not isinstance(request,dict) or not isinstance(snapshot,dict):
        raise ValueError('request and snapshot must be objects')
    issues=[]
    if request.get('mode')!='synthetic' or snapshot.get('mode')!='synthetic':
        issues.append('live source verification is not implemented')
    if snapshot.get('fetch_status')!='available':issues.append('source unavailable')
    source=snapshot.get('source_ref')
    if not isinstance(source,str) or not source.startswith('fixture://') or source != request.get('expected_source_ref'):
        issues.append('synthetic source reference missing or mismatched')
    if not isinstance(request.get('decision_key'),str) or not request['decision_key'].strip() or not isinstance(request.get('target'),dict) or not request['target']:
        issues.append('decision key and target required')
    if snapshot.get('verified_transport') is not True or snapshot.get('verified_authority') is not True:
        issues.append('fixture transport/authority verification missing')
    event=snapshot.get('decision')
    if not isinstance(event,dict):
        issues.append('decision unavailable');event={}
    if event.get('decision_key')!=request.get('decision_key') or event.get('target')!=request.get('target'):
        issues.append('decision key or target mismatch')
    roles=request.get('permitted_roles')
    if not isinstance(roles,list) or not roles or any(not isinstance(x,str) or not x for x in roles):
        issues.append('authorized role roster missing');roles=[]
    if event.get('actor_type')!='human' or event.get('role') not in roles:
        issues.append('actor or role not authorized in fixture roster')
    if not isinstance(event.get('actor'),str) or not event['actor'].strip():
        issues.append('actor identity missing')
    if event.get('status')!='Approved' or event.get('state')!='current':
        issues.append('decision is not current approved')
    try:
        observed=instant(event.get('observed_at'));expires=instant(event.get('expires_at'))
        fetched=instant(snapshot.get('fetched_at'))
        max_age=request.get('max_snapshot_age_seconds')
        if type(max_age) is not int or max_age<=0 or not 0 <= (now-fetched).total_seconds() <= max_age:
            issues.append('snapshot is stale or from the future')
        if not observed <= fetched <= now < expires:
            issues.append('decision is expired, future or not present at snapshot')
    except (ValueError,TypeError,AttributeError):
        issues.append('timestamps missing or invalid')
    return {'verdict':'Hold' if issues else 'Ready for human review','issues':issues,
            'mode':'synthetic','actual_approval':'Not run',
            'limitation':'Mock booleans and roles are fixture data; they do not establish identity or authority.'}

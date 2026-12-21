"""Read-only approval source contract; synthetic snapshots only, never live authorization."""
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

from eval_core import read_json
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gate_check import instant

POLICY_PATH = Path(__file__).with_name('approval_policy.synthetic.json')


def verify(decisions, authority, manifest, target, candidate, expected_policy_sha256, subjects, reviewed_at=None):
    policy, policy_hash = read_json(POLICY_PATH)
    if not isinstance(expected_policy_sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',expected_policy_sha256) or expected_policy_sha256 != policy_hash:
        raise ValueError('independent synthetic approval policy hash mismatch')
    if not isinstance(policy,dict) or type(policy.get('schema_version')) is not int or policy['schema_version'] != 1 or policy.get('mode') != 'synthetic':
        raise ValueError('unsupported approval policy')
    if not isinstance(target,dict) or not isinstance(candidate,str) or not re.fullmatch(r'[a-f0-9]{64}',candidate):
        raise ValueError('target and candidate fingerprint required')
    if not isinstance(subjects,dict) or set(subjects)!={'prd','intent','plan','candidate'} or any(not isinstance(v,str) or not v.startswith('fixture://') for v in subjects.values()):
        raise ValueError('independently validated traceability subjects required')
    if subjects['candidate']!='fixture://candidate/sha256:'+candidate:
        raise ValueError('traceability candidate mismatch')
    now=instant(reviewed_at) if reviewed_at else datetime.now(timezone.utc)
    age=policy.get('max_snapshot_age_seconds')
    if type(age) is not int or age<=0:raise ValueError('invalid snapshot freshness policy')
    for label,snapshot,ref in [('decision',decisions,policy.get('decision_source')),('authority',authority,policy.get('authority_source'))]:
        if (not isinstance(snapshot,dict) or type(snapshot.get('schema_version')) is not int or snapshot['schema_version'] != 1
                or snapshot.get('mode')!='synthetic' or snapshot.get('source_ref')!=ref
                or not isinstance(ref,str) or not ref.startswith('fixture://') or snapshot.get('fetch_status')!='complete'):
            raise ValueError(label+' synthetic source unavailable, incomplete or mismatched')
        fetched=instant(snapshot.get('fetched_at'))
        if not 0 <= (now-fetched).total_seconds() <= age:
            raise ValueError(label+' snapshot stale or future')
        if not isinstance(snapshot.get('revision'),str) or not snapshot['revision'].startswith('fixture://revision/'):
            raise ValueError(label+' source revision missing')
    if not isinstance(manifest,dict) or not isinstance(manifest.get('applicability'),list):
        raise ValueError('applicability manifest missing')
    required=policy.get('gate_decisions'); na_roles=policy.get('applicability_roles')
    if not isinstance(required,dict) or not required or not isinstance(na_roles,list) or not na_roles:
        raise ValueError('invalid decision policy')
    if any(not isinstance(v,dict) or v.get('status') not in ('Approved','Requested') or v.get('subject_kind') not in subjects
           for v in required.values()):
        raise ValueError('invalid gate decision policy')
    required={k:{'roles':v.get('roles'),'status':v['status'],'subject':subjects[v['subject_kind']],'record':None} for k,v in required.items()}
    for record in manifest['applicability']:
        if not isinstance(record,dict):raise ValueError('invalid applicability record')
        if record.get('status')=='N/A':
            ident=record.get('id')
            if not isinstance(ident,str) or not ident:raise ValueError('N/A identifier missing')
            key='applicability:'+ident
            if key in required:raise ValueError('duplicate applicability approval')
            required[key]={'roles':na_roles,'status':'Approved','subject':None,'record':record}
    events=decisions.get('events');people=authority.get('identities');grants=authority.get('mandates')
    if not all(isinstance(x,list) and all(isinstance(row,dict) for row in x) for x in (events,people,grants)):
        raise ValueError('events, identities and mandates must be arrays')
    accepted=[]
    for key,item in required.items():
        roles=item['roles']
        if not isinstance(key,str) or not isinstance(roles,list) or not roles or any(not isinstance(r,str) or not r for r in roles):
            raise ValueError('invalid decision roles')
        matching=[e for e in events if e.get('decision_key')==key]
        if len(matching)!=1:raise ValueError('decision missing or ambiguous: '+key)
        e=matching[0]; actor=e.get('actor');role=e.get('role')
        if (not isinstance(actor,str) or not actor.strip() or role not in roles or e.get('actor_type')!='human'
                or e.get('status')!=item['status'] or e.get('state')!='current'
                or e.get('target')!=target or e.get('candidate_fingerprint')!=candidate
                or (item['subject'] is not None and e.get('subject')!=item['subject'])
                or e.get('source_revision')!=decisions['revision']
                or not isinstance(e.get('source_ref'),str) or not e['source_ref'].startswith('fixture://')):
            raise ValueError('decision identity, state, target or candidate mismatch: '+key)
        observed=instant(e.get('observed_at'));expires=instant(e.get('expires_at'))
        if not observed <= instant(decisions['fetched_at']) <= now < expires or instant(authority['fetched_at']) < observed:
            raise ValueError('decision expired or not present in snapshot: '+key)
        identities=[p for p in people if p.get('id')==actor]
        if len(identities)!=1 or identities[0].get('type')!='human' or identities[0].get('state')!='active':
            raise ValueError('human identity missing, ambiguous or inactive: '+key)
        matches=[g for g in grants if g.get('actor')==actor and g.get('decision_key')==key and g.get('role')==role]
        if len(matches)!=1:raise ValueError('mandate missing or ambiguous: '+key)
        grant=matches[0]
        if grant.get('state')!='current' or grant.get('target')!=target or grant.get('source_revision')!=authority['revision']:
            raise ValueError('mandate revoked or scope mismatch: '+key)
        if not instant(grant.get('valid_from')) <= observed <= now < instant(grant.get('valid_until')):
            raise ValueError('mandate expired or outside decision time: '+key)
        record=item['record']
        if record is not None:
            decision=record.get('decision')
            if (not isinstance(decision,dict) or decision.get('actor')!=actor or decision.get('role')!=role
                    or decision.get('source_ref')!=e['source_ref'] or decision.get('status')!='Approved'
                    or decision.get('state')!='current' or decision.get('mode')!='synthetic'
                    or decision.get('actor_type')!='human'
                    or decision.get('target')!=target
                    or decision.get('observed_at')!=e['observed_at'] or decision.get('expires_at')!=e['expires_at']
                    or decision.get('candidate_fingerprint')!=candidate):
                raise ValueError('applicability record and source decision mismatch: '+key)
        accepted.append({'decision_key':key,'actor':actor,'role':role,'status':e['status'],
                         'subject':e.get('subject'),'source_ref':e['source_ref'],
                         'observed_at':e['observed_at'],'expires_at':e['expires_at']})
    by_key={e['decision_key']:e for e in accepted}
    ordered=('intent-approval','planning-request','execute-request')
    if all(key in by_key for key in ordered):
        milestones=[instant(by_key[key]['observed_at']) for key in ordered]
        if milestones!=sorted(milestones):raise ValueError('Intent, planning and execute decision order mismatch')
    return {'verdict':'Ready for human review','mode':'synthetic','target':target,'candidate_fingerprint':candidate,
            'policy_sha256':policy_hash,'decision_source_revision':decisions['revision'],
            'authority_source_revision':authority['revision'],
            'decision_snapshot_fetched_at':decisions['fetched_at'],'authority_snapshot_fetched_at':authority['fetched_at'],
            'accepted':accepted,'actual_approval':'Not run',
            'limitation':'Synthetic source and authority snapshots are self-reported; no live identity or mandate is verified.'}

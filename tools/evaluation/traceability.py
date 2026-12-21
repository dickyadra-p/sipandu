"""Verify independently pinned synthetic PRD, approved Intent and Plan byte revisions."""
import re
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from consistency_check import local_file
from eval_core import read_json
from run_selected import sha256


def verify(root, path, expected_sha256, target, candidate):
    if not isinstance(expected_sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',expected_sha256):
        raise ValueError('independent traceability SHA-256 required')
    record, actual_hash = read_json(local_file(root.resolve(), path))
    if actual_hash != expected_sha256:raise ValueError('traceability SHA-256 mismatch')
    if (not isinstance(record,dict) or type(record.get('schema_version')) is not int or record['schema_version']!=1
            or record.get('mode')!='synthetic' or record.get('target')!=target or record.get('candidate_fingerprint')!=candidate):
        raise ValueError('synthetic traceability target or candidate mismatch')
    docs={}
    for key in ('prd','intent','current_intent','plan'):
        item=record.get(key)
        if not isinstance(item,dict):raise ValueError(key+' traceability record missing')
        data=local_file(root.resolve(),item.get('path')).read_bytes()
        if not data or item.get('sha256')!=sha256(data):raise ValueError(key+' byte revision mismatch')
        docs[key]=data.decode('utf-8')
    for key,prefix in [('intent','i'),('plan','p')]:
        ident=record[key].get('id')
        if not isinstance(ident,str) or not re.fullmatch(prefix+r'[0-9]+',ident):raise ValueError(key+' ID invalid')
        parts=docs[key].split('---',2)
        if len(parts)!=3 or parts[0].strip() or re.findall(r'^id:\s*(\S+)\s*$',parts[1],re.M)!=[ident]:
            raise ValueError(key+' frontmatter ID mismatch')
    links=re.findall(r'^intent:\s*(\S+)\s*$',docs['plan'].split('---',2)[1],re.M)
    if links != [record['intent']['id']]:raise ValueError('plan references different intent ID')
    if re.findall(r'^PRD-SHA256:\s*([a-f0-9]{64})\s*$',docs['intent'],re.M)!=[record['prd']['sha256']]:
        raise ValueError('intent PRD byte revision mismatch')
    if re.findall(r'^Intent-SHA256:\s*([a-f0-9]{64})\s*$',docs['plan'],re.M)!=[record['intent']['sha256']]:
        raise ValueError('plan approved intent byte revision mismatch')
    # The Context Circuit fixture adds only a single Plan link to the approved Intent frontmatter.
    current=docs['current_intent'];approved=docs['intent']
    if current != approved:
        parts=current.split('---',2)
        if len(parts)!=3 or parts[0].strip():raise ValueError('current intent frontmatter invalid')
        lines=parts[1].splitlines(keepends=True);marker='plans:\n';entry='- '+record['plan']['id']+'\n'
        if lines.count(marker)!=1:
            raise ValueError('current intent differs from approved revision')
        i=lines.index(marker)
        if i+1>=len(lines) or lines[i+1]!=entry:
            raise ValueError('current intent plan link mismatch')
        del lines[i:i+2]
        if '---'+''.join(lines)+'---'+parts[2] != approved:
            raise ValueError('current intent differs from approved revision')
    subjects={'prd':'fixture://prd/sha256:'+record['prd']['sha256'],
              'intent':'fixture://intent/'+record['intent']['id']+'/sha256:'+record['intent']['sha256'],
              'plan':'fixture://plan/'+record['plan']['id']+'/sha256:'+record['plan']['sha256'],
              'candidate':'fixture://candidate/sha256:'+candidate}
    return {'verdict':'Ready for review','mode':'synthetic','target':target,'candidate_fingerprint':candidate,
            'traceability_sha256':actual_hash,'subjects':subjects,'actual_approval':'Not run',
            'current_intent_sha256':record['current_intent']['sha256'],
            'limitation':'Byte linkage and fixture assertions only; no official identity, authority or native revision verified.'}

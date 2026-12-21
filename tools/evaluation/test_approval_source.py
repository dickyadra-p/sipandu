import copy
from datetime import timedelta
from pathlib import Path
import shutil
import tempfile
import unittest

import approval_source
import prepare_bound_fixture
import synthetic_approval_source
import traceability
import synthetic_traceability
from eval_core import read_json
from gate_check import instant
from run_selected import sha256


class ApprovalSourceTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);out=self.root/'bound'
        prepare_bound_fixture.prepare(self.root,out,'a'*40)
        meta=synthetic_approval_source.prepare(self.root,out/'binding.json',out/'manifest.json',out/'decisions.json',out/'authority.json')
        self.policy=meta['policy_sha256'];self.manifest,_=read_json(out/'manifest.json')
        self.trace_record,_=read_json(self.root/meta['traceability'])
        self.binding,_=read_json(out/'binding.json');self.decisions,_=read_json(out/'decisions.json');self.authority,_=read_json(out/'authority.json')
        self.subjects=traceability.verify(self.root,meta['traceability'],meta['traceability_sha256'],
                                          self.binding['target'],self.binding['candidate_fingerprint'])['subjects']

    def verify(self,decisions=None,authority=None,manifest=None,policy=None):
        return approval_source.verify(self.decisions if decisions is None else decisions,
            self.authority if authority is None else authority,self.manifest if manifest is None else manifest,
            self.binding['target'],self.binding['candidate_fingerprint'],policy or self.policy,self.subjects)

    def test_ready_is_synthetic_not_real_approval(self):
        result=self.verify();self.assertEqual(result['verdict'],'Ready for human review')
        self.assertEqual(result['actual_approval'],'Not run');self.assertEqual(len(result['accepted']),9)

    def test_event_and_source_failures_hold(self):
        changes={
            'live':lambda x:x.update(mode='live'),
            'wrong-source':lambda x:x.update(source_ref='fixture://other'),
            'partial':lambda x:x.update(fetch_status='partial'),
            'stale':lambda x:x.update(fetched_at='2000-01-01T00:00:00Z'),
            'missing-revision':lambda x:x.pop('revision'),
            'wrong-revision':lambda x:x['events'][0].update(source_revision='fixture://revision/other'),
            'missing-decision':lambda x:x['events'].pop(0),
            'ambiguous-events':lambda x:x['events'].append(copy.deepcopy(x['events'][0])),
            'revoked-event':lambda x:x['events'][0].update(state='revoked'),
            'rejected-event':lambda x:x['events'][0].update(status='Rejected'),
            'actor-agent':lambda x:x['events'][0].update(actor_type='agent'),
            'unknown-actor':lambda x:x['events'][0].update(actor='fixture-unknown'),
            'wrong-role':lambda x:x['events'][0].update(role='engineer'),
            'wrong-target':lambda x:x['events'][0]['target'].update(scope='other'),
            'wrong-candidate':lambda x:x['events'][0].update(candidate_fingerprint='0'*64),
            'wrong-subject':lambda x:x['events'][0].update(subject='fixture://candidate@other'),
            'expired':lambda x:x['events'][0].update(expires_at='2000-01-01T00:00:00Z'),
        }
        for name,change in changes.items():
            value=copy.deepcopy(self.decisions);change(value)
            with self.subTest(name=name),self.assertRaises((ValueError,TypeError,AttributeError)):self.verify(decisions=value)
        with self.assertRaisesRegex(ValueError,'policy hash'):self.verify(policy='0'*64)

    def test_identity_and_mandate_failures_hold(self):
        changes={
            'inactive-identity':lambda x:x['identities'][0].update(state='inactive'),
            'duplicate-identity':lambda x:x['identities'].append(copy.deepcopy(x['identities'][0])),
            'missing-mandate':lambda x:x['mandates'].pop(0),
            'duplicate-mandate':lambda x:x['mandates'].append(copy.deepcopy(x['mandates'][0])),
            'revoked-mandate':lambda x:x['mandates'][0].update(state='revoked'),
            'expired-mandate':lambda x:x['mandates'][0].update(valid_until='2000-01-01T00:00:00Z'),
            'scope-mandate':lambda x:x['mandates'][0]['target'].update(scope='other'),
            'revision-mandate':lambda x:x['mandates'][0].update(source_revision='fixture://revision/other'),
            'partial-authority':lambda x:x.update(fetch_status='partial'),
        }
        for name,change in changes.items():
            value=copy.deepcopy(self.authority);change(value)
            with self.subTest(name=name),self.assertRaises((ValueError,TypeError,AttributeError)):self.verify(authority=value)

    def test_applicability_decision_must_match_source_and_candidate(self):
        for field,bad in [('actor','other'),('candidate_fingerprint','0'*64),('source_ref','fixture://different'),
                          ('state','revoked'),('observed_at','2000-01-01T00:00:00Z')]:
            manifest=copy.deepcopy(self.manifest);manifest['applicability'][-1]['decision'][field]=bad
            with self.subTest(field=field),self.assertRaises(ValueError):self.verify(manifest=manifest)

    def test_intent_planning_execute_order_is_required(self):
        decisions=copy.deepcopy(self.decisions)
        intent=next(e for e in decisions['events'] if e['decision_key']=='intent-approval')
        planning=next(e for e in decisions['events'] if e['decision_key']=='planning-request')
        planning['observed_at']=(instant(intent['observed_at'])-timedelta(seconds=1)).isoformat()
        with self.assertRaisesRegex(ValueError,'decision order'):self.verify(decisions=decisions)

    def test_new_coherent_revisions_cannot_reuse_old_approval(self):
        for kind in ('prd','intent','plan'):
            with self.subTest(kind=kind):
                out=self.root/('revised-'+kind);out.mkdir();paths={}
                for key in ('prd','intent','current_intent','plan'):
                    path=out/(key+'.md');shutil.copyfile(self.root/self.trace_record[key]['path'],path);paths[key]=path
                if kind=='prd':
                    old=self.trace_record['prd']['sha256'];paths['prd'].write_text(paths['prd'].read_text()+'\nnew PRD\n')
                    new=sha256(paths['prd'].read_bytes())
                    for key in ('intent','current_intent'):
                        paths[key].write_text(paths[key].read_text().replace('PRD-SHA256: '+old,'PRD-SHA256: '+new))
                if kind=='intent':
                    for key in ('intent','current_intent'):paths[key].write_text(paths[key].read_text()+'\nnew Intent\n')
                if kind in ('prd','intent'):
                    old=self.trace_record['intent']['sha256'];new=sha256(paths['intent'].read_bytes())
                    paths['plan'].write_text(paths['plan'].read_text().replace('Intent-SHA256: '+old,'Intent-SHA256: '+new))
                if kind=='plan':paths['plan'].write_text(paths['plan'].read_text()+'\nnew Plan\n')
                meta=synthetic_traceability.prepare(self.root,self.root/'bound/binding.json',out/'trace.json',
                    paths['prd'],paths['intent'],paths['plan'],current_intent=paths['current_intent'])
                subjects=traceability.verify(self.root,meta['traceability'],meta['traceability_sha256'],
                    self.binding['target'],self.binding['candidate_fingerprint'])['subjects']
                with self.assertRaisesRegex(ValueError,'decision identity, state, target or candidate mismatch'):
                    approval_source.verify(self.decisions,self.authority,self.manifest,self.binding['target'],
                        self.binding['candidate_fingerprint'],self.policy,subjects)


if __name__=='__main__':unittest.main()

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import pin_registry
from run_selected import write_json


class PinRegistryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.target = {'project': 'fixture', 'revision': 'rev'}; self.candidate = 'a' * 64
        self.record = {'schema_version': 1, 'mode': 'synthetic', 'source_ref': 'fixture://independent-pin-registry/v1',
            'state': 'current', 'observed_at': '2020-01-01T00:00:00Z', 'expires_at': '2100-01-01T00:00:00Z',
            'target': self.target, 'candidate_fingerprint': self.candidate, 'crosswalk_sha256': 'b' * 64}
        actors = {}
        for role in ('candidate_author', 'pin_publisher', 'pin_reviewer'):
            actors[role] = {'id': 'fixture://person/' + role, 'role': role, 'type': 'human', 'state': 'active'}
            if role != 'candidate_author':
                actors[role]['mandate'] = {'state': 'current', 'target': self.target,
                    'valid_from': '2019-01-01T00:00:00Z', 'valid_until': '2100-01-01T00:00:00Z'}
        self.record['actors'] = actors
        self.record['decision'] = {'actor': actors['pin_reviewer']['id'], 'status': 'Approved',
            'state': 'current', 'subject': 'fixture://crosswalk/sha256:' + 'b' * 64}

    def tearDown(self): self.temp.cleanup()

    def verify(self, data, pin=None):
        path=self.root/'registry.json';path.write_text(json.dumps(data))
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        return pin_registry.verify(self.root,'registry.json',pin or digest,self.target,self.candidate,'2026-01-01T00:00:00Z')

    def two_person_record(self):
        data=copy.deepcopy(self.record)
        data['actors']['pin_publisher']['id']=data['actors']['candidate_author']['id']
        evidence=self.root/'evidence.txt'; evidence.write_text('fixture peer review and protected CI settings\n')
        owner={'id':data['actors']['pin_reviewer']['id'],'role':'risk_owner','type':'human','state':'active',
               'mandate':{'state':'current','target':self.target,'valid_from':'2020-01-01T00:00:00Z','valid_until':'2100-01-01T00:00:00Z'}}
        data['compensation']={'reason':'two person team','control':'peer review and protected pin review',
            'target':self.target,'candidate_fingerprint':self.candidate,'crosswalk_sha256':'b'*64,
            'evidence':{'path':'evidence.txt','sha256':hashlib.sha256(evidence.read_bytes()).hexdigest()},
            'confirmation':{'actor':owner,'status':'Accepted','state':'current','target':self.target,
                'candidate_fingerprint':self.candidate,'crosswalk_sha256':'b'*64,
                'confirmed_at':'2025-01-01T00:00:00Z','expires_at':'2030-01-01T00:00:00Z'}}
        body={k:v for k,v in data['compensation'].items() if k!='confirmation'}
        data['compensation']['confirmation']['compensation_sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
        return data

    def test_valid_and_mismatched_pin(self):
        self.assertEqual(self.verify(self.record)['crosswalk_sha256'],'b'*64)
        with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):self.verify(self.record,'0'*64)

    def test_role_separation_and_mandates(self):
        for mutation in ('same_author','same_reviewer','revoked','expired','wrong_target','inactive','revoked_decision'):
            data=copy.deepcopy(self.record); actors=data['actors']
            if mutation=='same_author':actors['pin_publisher']['id']=actors['candidate_author']['id']
            if mutation=='same_reviewer':actors['pin_reviewer']['id']=actors['pin_publisher']['id']
            if mutation=='revoked':actors['pin_publisher']['mandate']['state']='revoked'
            if mutation=='expired':actors['pin_reviewer']['mandate']['valid_until']='2021-01-01T00:00:00Z'
            if mutation=='wrong_target':data['target']={}
            if mutation=='inactive':actors['pin_reviewer']['state']='inactive'
            if mutation=='revoked_decision':data['decision']['state']='revoked'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):self.verify(data)

    def test_path_and_missing_are_rejected(self):
        with self.assertRaises((ValueError,OSError)):pin_registry.verify(self.root,'../outside','0'*64,self.target,self.candidate)
        with self.assertRaises((ValueError,OSError)):pin_registry.verify(self.root,'missing','0'*64,self.target,self.candidate)

    def test_two_person_compensation_is_synthetic_only(self):
        result=self.verify(self.two_person_record())
        self.assertTrue(result['role_overlap'])
        self.assertEqual(result['compensation'],'synthetic fixture accepted')
        self.assertEqual(result['actual_approval'],'Not run')

    def test_compensation_fails_closed(self):
        for mutation in ('no_compensation','reason','control','missing_evidence','bad_evidence','outside',
                         'no_confirmation','revoked','expired','future','wrong_candidate','wrong_target',
                         'wrong_crosswalk','changed_control','inactive_owner','revoked_mandate','expired_mandate','one_person'):
            data=self.two_person_record(); c=data['compensation']; h=c['confirmation']
            if mutation=='no_compensation':data.pop('compensation')
            if mutation=='reason':c['reason']='  '
            if mutation=='control':c['control']=''
            if mutation=='missing_evidence':c.pop('evidence')
            if mutation=='bad_evidence':c['evidence']['sha256']='0'*64
            if mutation=='outside':c['evidence']['path']='../evidence.txt'
            if mutation=='no_confirmation':c.pop('confirmation')
            if mutation=='revoked':h['state']='revoked'
            if mutation=='expired':h['expires_at']='2021-01-01T00:00:00Z'
            if mutation=='future':h['confirmed_at']='2029-01-01T00:00:00Z'
            if mutation=='wrong_candidate':h['candidate_fingerprint']='c'*64
            if mutation=='wrong_target':h['target']={}
            if mutation=='wrong_crosswalk':c['crosswalk_sha256']='c'*64
            if mutation=='changed_control':c['control']='changed after confirmation'
            if mutation=='inactive_owner':h['actor']['state']='inactive'
            if mutation=='revoked_mandate':h['actor']['mandate']['state']='revoked'
            if mutation=='expired_mandate':h['actor']['mandate']['valid_until']='2021-01-01T00:00:00Z'
            if mutation=='one_person':
                only=data['actors']['candidate_author']['id']
                data['actors']['pin_reviewer']['id']=only;data['decision']['actor']=only;h['actor']['id']=only
            with self.subTest(mutation=mutation),self.assertRaises((ValueError,OSError,TypeError)):self.verify(data)

if __name__ == '__main__':unittest.main()

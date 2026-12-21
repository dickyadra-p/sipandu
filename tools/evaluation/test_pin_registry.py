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

if __name__ == '__main__':unittest.main()

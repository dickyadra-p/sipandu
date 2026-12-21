import copy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

import prepare_bound_fixture
import provenance
import synthetic_provenance
from eval_core import read_json


class SyntheticProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.out=self.root/'fixture';self.commit='a'*40
        prepare_bound_fixture.prepare(self.root,self.out,self.commit)
        meta=synthetic_provenance.prepare(self.root,self.out/'binding.json',self.out/'provenance.json')
        self.policy_hash=meta['policy_sha256'];self.packet,_=read_json(self.out/'provenance.json')
        self.binding,_=read_json(self.out/'binding.json');self.target=self.binding['target']

    def verify(self, packet=None, policy=None, commit=None):
        return provenance.verify(self.root,self.packet if packet is None else packet,self.binding,self.target,
                                 commit or self.commit, policy or self.policy_hash)

    def test_complete_synthetic_receipts_only_ready_for_review(self):
        result=self.verify();self.assertEqual(result['verdict'],'Ready for review')
        self.assertEqual(result['actual_provenance_verification'],'Not run')

    def test_missing_and_mismatched_receipts_fail_closed(self):
        def delete_capture(x):del x['capture']
        changes={
            'missing':delete_capture,
            'source-identity':lambda x:x['source'].update(source_ref='fixture://other'),
            'builder':lambda x:x['build'].update(builder='fixture://other'),
            'runner':lambda x:x['capture'].update(runner='fixture://other'),
            'observer':lambda x:x['target_observation'].update(observer='fixture://other'),
            'build-source':lambda x:x['build'].update(source_commit='b'*40),
            'materials':lambda x:x['build']['materials'].update(config='0'*64),
            'build-id':lambda x:x['capture'].update(build_id='fixture://build/other'),
            'capture-hash':lambda x:x['capture']['capture_sha256'].update(rag='0'*64),
            'target-scope':lambda x:x['target_observation']['target'].update(scope='other'),
            'target-materials':lambda x:x['target_observation']['materials'].update(config='0'*64),
            'revoked':lambda x:x['build'].update(state='revoked'),
            'expired':lambda x:x['capture'].update(expires_at='2000-01-01T00:00:00Z'),
            'future':lambda x:x['source'].update(observed_at='2999-01-01T00:00:00Z'),
            'event-order':lambda x:x['capture'].update(observed_at=x['source']['observed_at']),
            'live-mode':lambda x:x.update(mode='live'),
        }
        for name,change in changes.items():
            packet=copy.deepcopy(self.packet);change(packet)
            with self.subTest(name=name),self.assertRaises((ValueError,TypeError,AttributeError)):
                self.verify(packet)
        with self.assertRaisesRegex(ValueError,'policy hash'):self.verify(policy='0'*64)
        with self.assertRaisesRegex(ValueError,'commit mismatch'):self.verify(commit='b'*40)

    def test_source_snapshot_bytes_and_scope_are_verified(self):
        path=self.root/self.packet['source']['snapshot_path'];path.write_text('changed')
        with self.assertRaisesRegex(ValueError,'snapshot'):self.verify()
        altered=copy.deepcopy(self.packet);altered['source']['snapshot_path']='../outside.txt'
        with self.assertRaises((ValueError,OSError)):self.verify(altered)


if __name__=='__main__':unittest.main()

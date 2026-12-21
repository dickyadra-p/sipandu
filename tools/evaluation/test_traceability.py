import copy
import json
from pathlib import Path
import tempfile
import unittest

import prepare_bound_fixture
import synthetic_traceability
import traceability
from eval_core import read_json
from run_selected import sha256


class TraceabilityTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.out=self.root/'bound'
        prepare_bound_fixture.prepare(self.root,self.out,'a'*40)
        self.binding,_=read_json(self.out/'binding.json')
        self.meta=synthetic_traceability.prepare(self.root,self.out/'binding.json',self.out/'trace.json')
        self.record,_=read_json(self.out/'trace.json')

    def verify(self,hash_value=None):
        return traceability.verify(self.root,self.meta['traceability'],hash_value or self.meta['traceability_sha256'],
                                   self.binding['target'],self.binding['candidate_fingerprint'])

    def write(self,value):
        path=self.out/'trace.json';path.write_text(json.dumps(value)+'\n');return sha256(path.read_bytes())

    def test_valid_crosswalk_has_exact_subject_revisions(self):
        result=self.verify();self.assertEqual(result['verdict'],'Ready for review')
        self.assertIn(self.record['prd']['sha256'],result['subjects']['prd'])
        self.assertIn(self.record['intent']['sha256'],result['subjects']['intent'])
        self.assertIn(self.record['plan']['sha256'],result['subjects']['plan'])
        self.assertEqual(result['actual_approval'],'Not run')

    def test_unpinned_or_changed_documents_hold(self):
        with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):self.verify('0'*64)
        for kind in ('prd','intent','plan'):
            path=self.root/self.record[kind]['path'];original=path.read_bytes();path.write_bytes(original+b'\nchanged')
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'byte revision mismatch'):self.verify()
            path.write_bytes(original)

    def test_repin_does_not_hide_inconsistent_cross_links(self):
        for kind in ('prd','intent'):
            record=copy.deepcopy(self.record);path=self.root/record[kind]['path'];original=path.read_bytes()
            path.write_bytes(original+b'\nchanged');record[kind]['sha256']=sha256(path.read_bytes());digest=self.write(record)
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'revision mismatch'):self.verify(digest)
            path.write_bytes(original)
        record=copy.deepcopy(self.record);record['plan']['id']='p9999';digest=self.write(record)
        with self.assertRaisesRegex(ValueError,'frontmatter ID mismatch'):self.verify(digest)

    def test_missing_wrong_scope_or_outside_path_hold(self):
        for field,bad in [('target',{}),('candidate_fingerprint','0'*64),('mode','live')]:
            record=copy.deepcopy(self.record);record[field]=bad;digest=self.write(record)
            with self.subTest(field=field),self.assertRaises(ValueError):self.verify(digest)
        record=copy.deepcopy(self.record);record['prd']['path']='../outside';digest=self.write(record)
        with self.assertRaises((ValueError,OSError)):self.verify(digest)

    def test_current_intent_allows_only_exact_plan_link_metadata(self):
        record=copy.deepcopy(self.record);approved=(self.root/record['intent']['path']).read_text()
        front,body=approved.split('---\n',2)[1:]
        current='---\n'+front+'plans:\n- '+record['plan']['id']+'\n---\n'+body
        current_path=self.out/'current-intent.md';current_path.write_text(current)
        record['current_intent']={'path':current_path.relative_to(self.root).as_posix(),'sha256':sha256(current_path.read_bytes())}
        digest=self.write(record);self.assertEqual(self.verify(digest)['verdict'],'Ready for review')
        current_path.write_text(current+'\nmodified content\n');record['current_intent']['sha256']=sha256(current_path.read_bytes())
        digest=self.write(record)
        with self.assertRaisesRegex(ValueError,'differs from approved revision'):self.verify(digest)


if __name__=='__main__':unittest.main()

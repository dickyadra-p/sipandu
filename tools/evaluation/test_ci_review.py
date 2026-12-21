import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import catalog
import ci_review
from profile_mapper import CHECKS, OVERLAYS


class InventoryContractTest(unittest.TestCase):
    def setUp(self):
        self.target = {'project':'demo','environment':'local','scope':'test','revision':'rev-1'}
        self.release = {'mode':'synthetic','active_profiles':['PROF-RAG'],
                        'required_suites':{'rag':{},'inference':{},'harness':{}}}
        self.cat_hash = hashlib.sha256(catalog.PATH.read_bytes()).hexdigest()
        ids, _ = catalog.required_topics(self.release,self.cat_hash)
        self.inventory = {'schema_version':1,'target':self.target,'mode':'synthetic',
                          'active_profiles':['PROF-RAG'],'source_ref':'fixture://inventory',
                          'catalog_sha256':self.cat_hash,'required_check_ids':sorted(ids)}
        self.manifest = {'applicability':[{'id':x,'status':'Applicable'} for x in ids]}

    def test_inventory_requires_exact_catalog_topics(self):
        ci_review.verify_inventory(self.inventory,self.manifest,self.release,self.target,self.cat_hash)
        missing = copy.deepcopy(self.manifest)
        missing['applicability'].pop()
        with self.assertRaisesRegex(ValueError,'do not match'):
            ci_review.verify_inventory(self.inventory,missing,self.release,self.target,self.cat_hash)
        # Omitting the same required topic from both inventory and records must still fail.
        inv=copy.deepcopy(self.inventory); doc=copy.deepcopy(self.manifest)
        inv['required_check_ids'].remove('RAG-CITATION')
        doc['applicability']=[x for x in doc['applicability'] if x['id']!='RAG-CITATION']
        with self.assertRaisesRegex(ValueError,'catalog-required'):
            ci_review.verify_inventory(inv,doc,self.release,self.target,self.cat_hash)

    def test_inventory_binds_mode_profiles_target_and_pinned_catalog(self):
        for key,value in [('mode','live'),('target',{}),('active_profiles',['PROF-ACTION']),
                          ('source_ref',''),('catalog_sha256','0'*64)]:
            bad=copy.deepcopy(self.inventory); bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                ci_review.verify_inventory(bad,self.manifest,self.release,self.target,self.cat_hash)
        with self.assertRaises(ValueError):
            ci_review.verify_inventory(self.inventory,self.manifest,self.release,self.target,'0'*64)

    def test_each_profile_and_suite_contributes_catalog_topics(self):
        for profile, topics in CHECKS.items():
            with self.subTest(profile=profile):
                release={'active_profiles':[profile],'required_suites':{'inference':{}}}
                ids,_=catalog.required_topics(release,self.cat_hash)
                self.assertTrue({x[0] for x in topics}.issubset(ids))
        for suite, topics in OVERLAYS.items():
            with self.subTest(suite=suite):
                release={'active_profiles':[],'required_suites':{suite:{}}}
                ids,_=catalog.required_topics(release,self.cat_hash)
                self.assertTrue({x[0] for x in topics}.issubset(ids))

    def test_mapper_and_versioned_catalog_match(self):
        data=json.loads(catalog.PATH.read_text())
        self.assertEqual(data['profiles'],json.loads(json.dumps(CHECKS)))
        self.assertEqual(data['overlays'],json.loads(json.dumps(OVERLAYS)))

    def test_snapshot_hashes_are_recorded_independently_while_held(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); decision=root/'decision.json'; authority=root/'authority.json'
            decision.write_text('{"decision":"synthetic"}\n')
            authority.write_text('{"authority":"synthetic"}\n')
            def run(name, dec, auth):
                out=root/name
                self.assertEqual(ci_review.run_ci(root,'','','','','','',out,
                    approval_source_path=dec, authority_source_path=auth),2)
                return json.loads((out/'ci-review.json').read_text())
            result=run('both','decision.json','authority.json')
            self.assertEqual(result['approval_source_sha256'],hashlib.sha256(decision.read_bytes()).hexdigest())
            self.assertEqual(result['authority_source_sha256'],hashlib.sha256(authority.read_bytes()).hexdigest())
            self.assertEqual(result['approval_source_verdict'],'Hold')
            result=run('missing','decision.json','missing.json')
            self.assertEqual(result['approval_source_sha256'],hashlib.sha256(decision.read_bytes()).hexdigest())
            self.assertIsNone(result['authority_source_sha256'])
            authority.write_text('{bad json')
            result=run('malformed','decision.json','authority.json')
            self.assertIsNone(result['authority_source_sha256'])
            result=run('outside','../outside.json','decision.json')
            self.assertIsNone(result['approval_source_sha256'])
            self.assertEqual(result['authority_source_sha256'],hashlib.sha256(decision.read_bytes()).hexdigest())

    def test_missing_inputs_emit_hold_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'out'
            result=ci_review.run_ci(Path(temp),'','','','','','',out)
            self.assertEqual(result,2)
            for filename in ('ci-review.json','applicability-review.json','binding-review.json'):
                self.assertEqual(json.loads((out/filename).read_text())['verdict'],'Hold')
            self.assertIn('Hold',(out/'REVIEW.md').read_text())

if __name__=='__main__':unittest.main()

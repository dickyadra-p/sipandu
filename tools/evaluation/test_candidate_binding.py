import copy
import json
from pathlib import Path
import tempfile
import unittest

import candidate_binding
import prepare_bound_fixture
from eval_core import read_json
from run_selected import sha256, write_json


class CandidateBindingTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.out=self.root/'bound';self.commit='a'*40
        prepare_bound_fixture.prepare(self.root,self.out,self.commit)
        self.binding,_=read_json(self.out/'binding.json');self.release,_=read_json(self.out/'release.json')
        self.project,_=read_json(self.out/'project.json');self.target=self.binding['target']
        self.report={'suites':[{'suite':k,'captures_sha256':v} for k,v in self.binding['captures'].items()]}

    def verify(self,binding=None,commit=None,release=None,report=None):
        return candidate_binding.verify(self.root,binding or self.binding,commit or self.commit,
                self.target,release or self.release,'bound/project.json',report or self.report)

    def test_bound_bytes_and_candidate_are_consistent(self):
        self.assertEqual(self.verify()['verdict'],'Ready for review')

    def test_commit_components_and_scope_mismatch_hold(self):
        with self.assertRaisesRegex(ValueError,'commit mismatch'):self.verify(commit='b'*40)
        wrong=copy.deepcopy(self.binding);wrong['target']['scope']='other'
        with self.assertRaisesRegex(ValueError,'target mismatch'):self.verify(binding=wrong)
        wrong=copy.deepcopy(self.binding);del wrong['components']['corpus']
        with self.assertRaisesRegex(ValueError,'component missing'):self.verify(binding=wrong)
        path=self.root/self.binding['components']['build']['path'];path.write_text('tampered')
        with self.assertRaisesRegex(ValueError,'component hash mismatch'):self.verify()

    def test_capture_must_bind_to_candidate_even_if_hash_updated(self):
        path=self.out/self.project['inputs']['inference']['captures'];capture,_=read_json(path)
        capture['candidate']['fingerprint']='0'*64;path.unlink();write_json(path,capture)
        digest=sha256(path.read_bytes());self.binding['captures']['inference']=digest
        self.project['inputs']['inference']['captures_sha256']=digest
        (self.out/'project.json').write_text(json.dumps(self.project))
        next(x for x in self.report['suites'] if x['suite']=='inference')['captures_sha256']=digest
        with self.assertRaisesRegex(ValueError,'capture candidate mismatch'):self.verify()

    def test_triggered_profiles_require_material_components(self):
        for suite,component in [('action','tools-policy'),('agentic','tools-policy'),('ml_dl','dataset')]:
            release=copy.deepcopy(self.release);release['required_suites'][suite]={}
            binding=copy.deepcopy(self.binding);binding['components'].pop(component,None)
            with self.subTest(suite=suite),self.assertRaisesRegex(ValueError,component):
                self.verify(binding=binding,release=release)
        release=copy.deepcopy(self.release);release['active_profiles'].append('PROF-GEN')
        binding=copy.deepcopy(self.binding);del binding['components']['prompt']
        with self.assertRaisesRegex(ValueError,'prompt'):self.verify(binding=binding,release=release)

    def test_missing_capture_or_source_and_live_are_rejected(self):
        b=copy.deepcopy(self.binding);del b['captures']['rag']
        with self.assertRaisesRegex(ValueError,'incomplete'):self.verify(binding=b)
        b=copy.deepcopy(self.binding);b['source_ref']='untrusted'
        with self.assertRaisesRegex(ValueError,'source reference'):self.verify(binding=b)
        b=copy.deepcopy(self.binding);b['mode']='live'
        with self.assertRaisesRegex(ValueError,'synthetic mode'):self.verify(binding=b)

    def test_project_manifest_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as other:
            path=Path(other)/'project.json';path.write_text(json.dumps(self.project))
            with self.assertRaisesRegex(ValueError,'project manifest outside'):
                candidate_binding.verify(self.root,self.binding,self.commit,self.target,self.release,str(path),self.report)

    def test_capture_must_be_object(self):
        path=self.out/self.project['inputs']['inference']['captures'];path.write_text('[]')
        digest=sha256(path.read_bytes());self.binding['captures']['inference']=digest
        self.project['inputs']['inference']['captures_sha256']=digest
        (self.out/'project.json').write_text(json.dumps(self.project))
        next(x for x in self.report['suites'] if x['suite']=='inference')['captures_sha256']=digest
        with self.assertRaisesRegex(ValueError,'capture candidate mismatch'):self.verify()

if __name__=='__main__':unittest.main()

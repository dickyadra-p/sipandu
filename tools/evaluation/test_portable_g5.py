import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import verify_portable_g5 as portable


def sha(data): return hashlib.sha256(data).hexdigest()
def enc(data): return (json.dumps(data, indent=2) + '\n').encode()


class PortableG5Test(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.target = {'project': 'synthetic', 'environment': 'local-dry-run'}
        self.commit = '1' * 40; self.files = {}
        component_data = {x: ('synthetic-' + x).encode() for x in ('build', 'config', 'corpus')}
        component_hashes = {k: sha(v) for k, v in component_data.items()}
        self.candidate = sha(portable.canonical({'schema_version': 1, 'source_commit': self.commit, 'components': component_hashes}))
        components = {k: {'sha256': v} for k, v in component_hashes.items()}
        for k, v in component_data.items(): self.put('fixture/component-' + k + '.txt', v)
        manifest = {'release': 'A', 'commit': self.commit, 'environment': 'local-dry-run',
                    'artifact': {'path': 'A/search', 'sha256': component_hashes['build']},
                    'config': {'path': 'A/config', 'sha256': component_hashes['config']},
                    'corpus': {'path': 'A/corpus', 'sha256': component_hashes['corpus']}}
        manifest['fingerprint'] = sha(json.dumps(manifest, sort_keys=True).encode())
        mb = {'release': 'B', 'commit': '2' * 40, 'environment': 'local-dry-run'}
        mb['fingerprint'] = sha(json.dumps(mb, sort_keys=True).encode())
        self.ma = manifest; self.mb = mb
        for name, component in (('search', 'build'), ('config', 'config'), ('corpus', 'corpus')):
            self.put('dry/staging/A/' + name, component_data[component])
        self.obj('dry/G3-manifest-A.json', manifest); self.obj('dry/G3-manifest-B.json', mb)
        suites=[]; captures={}
        for name in ('rag', 'inference', 'harness'):
            capture={'mode':'synthetic','candidate':{'fingerprint':self.candidate}}
            report={'mode':'synthetic','status':'Pass','target_fingerprint':self.candidate}
            cp=enc(capture); rp=enc(report);captures[name]=sha(cp)
            self.put('fixture/'+name+'-capture.json',cp);self.put('fixture/review/reports/'+name+'.json',rp)
            suites.append({'suite':name,'status':'Pass','fingerprint':self.candidate,'captures_sha256':sha(cp),'report_sha256':sha(rp)})
        binding={'mode':'synthetic','target':self.target,'source_commit':self.commit,'components':components,
                 'candidate_fingerprint':self.candidate,'captures':captures}
        self.obj('fixture/binding.json',binding)
        self.obj('fixture/review/review.json',{'suites':suites})
        docs={'prd':'prd.md','intent':'G2-intent-approved.md','current_intent':'G2-intent.md','plan':'G2-plan.md'}
        trace={'target':self.target,'candidate_fingerprint':self.candidate}
        for key,name in docs.items():
            contents=('fixture '+name).encode();self.put('fixture/'+name,contents);trace[key]={'sha256':sha(contents)}
        trace['intent']['id']='i100';trace['plan']['id']='p1000';self.obj('fixture/trace.json',trace)
        self.obj('dry/G1-preflight.json',{'prd_sha256':trace['prd']['sha256'],'live_preflight':'Not run',
                 'cases':{'Both fields present, PM selectable':'Pass'}})
        self.obj('dry/G2-summary.json',{'intent':'i100','plan':'p1000','check':True,
                 'approved_intent_sha256':trace['intent']['sha256'],'plan_sha256':trace['plan']['sha256']})
        evidence=b'synthetic review';self.put('fixture/compensation-evidence.txt',evidence)
        comp={'reason':'two engineers','control':'review','target':self.target,'candidate_fingerprint':self.candidate,
              'crosswalk_sha256':self.hash('fixture/trace.json'),'evidence':{'sha256':sha(evidence)}}
        actor={'id':'fixture://person/B','role':'risk_owner','type':'human','state':'active',
               'mandate':{'state':'current','target':self.target,'valid_from':'2020-01-01T00:00:00Z','valid_until':'2100-01-01T00:00:00Z'}}
        comp['confirmation']={'actor':actor,'status':'Accepted','state':'current','target':self.target,
             'candidate_fingerprint':self.candidate,'crosswalk_sha256':self.hash('fixture/trace.json'),
             'confirmed_at':'2020-01-01T00:00:00Z','expires_at':'2100-01-01T00:00:00Z',
             'compensation_sha256':sha(portable.canonical(comp))}
        grant={'state':'current','target':self.target,'valid_from':'2020-01-01T00:00:00Z','valid_until':'2100-01-01T00:00:00Z'}
        actors={}
        for role, person in (('candidate_author','A'),('pin_publisher','A'),('pin_reviewer','B')):
            actors[role]={'id':'fixture://person/'+person,'role':role,'type':'human','state':'active'}
            if role!='candidate_author':actors[role]['mandate']=copy.deepcopy(grant)
        registry={'mode':'synthetic','state':'current','observed_at':'2020-01-01T00:00:00Z','expires_at':'2100-01-01T00:00:00Z',
            'target':self.target,'candidate_fingerprint':self.candidate,'crosswalk_sha256':self.hash('fixture/trace.json'),
            'actors':actors,'compensation':comp,
            'decision':{'actor':'fixture://person/B','status':'Approved','state':'current',
                        'subject':'fixture://crosswalk/sha256:'+self.hash('fixture/trace.json')}}
        self.obj('fixture/pin.json',registry)
        self.obj('fixture/review/pin-registry-review.json',{'verdict':'Ready for review','role_overlap':True,'actual_approval':'Not run'})
        ci={'verdict':'Pass','actual_release_approval':'Not run','binding_verdict':'Ready for review',
            'traceability_verdict':'Ready for review','approval_source_verdict':'Ready for human review','pin_registry_verdict':'Ready for review',
            'profile_report_sha256':self.hash('fixture/review/review.json'),'pin_registry_report_sha256':self.hash('fixture/review/pin-registry-review.json'),
            'pin_registry_sha256':self.hash('fixture/pin.json'),'traceability_sha256':self.hash('fixture/trace.json'),'target':self.target}
        self.obj('fixture/review/ci-review.json',ci)
        for n,m in (('G4-A-start-deploy_fixture',manifest),('G4-B-injected-deploy_fixture',mb),('G4-A-restored-rollback_fixture',manifest)):
            self.obj('dry/'+n+'.json',{'exit':0,'stdout':json.dumps({'active':m['release'],'fingerprint':m['fingerprint'],'commit':m['commit']})})
        for n in ('G4-A-start-acceptance','G4-A-restored-acceptance'):
            self.obj('dry/'+n+'.json',{'fingerprint':manifest['fingerprint'],'totals':{'TEST-001':20,'TEST-002':5,'TEST-003':1}})
        self.obj('dry/G4-summary.json',{'same_A_manifest':True,'start_A':{'smoke':'Pass'},'fault_B':{'smoke':'Fail'},'restored_A':{'smoke':'Pass'}})
        self.obj('dry/G5-decision.json',{'restored_A':'Pass for local recovery','failed_B':'No-Go',
                                        'mismatched_B_evidence':'Hold','real_release_decision':'Not run'})
        self.obj('dry/G5-baseline-roi.json',{'mode':'synthetic','scenarios':{'base-limited-pilot':{'verdict':'Go limited pilot'}}})
        self.obj('decision.json',{'mode':'synthetic','target':self.target,'source_commit':self.commit,'suite_candidate_fingerprint':self.candidate,
             'rollback_target_manifest_fingerprint':manifest['fingerprint'],'manifest_a_sha256':self.hash('dry/G3-manifest-A.json'),
             'ci_review_sha256':self.hash('fixture/review/ci-review.json'),'rollback_summary_sha256':self.hash('dry/G4-summary.json'),
             'source_g5_sha256':self.hash('dry/G5-decision.json'),'roi_sha256':self.hash('dry/G5-baseline-roi.json'),
             'recommendation':'Go limited pilot (synthetic)','actual_approval':'Not run'})

    def tearDown(self): self.temp.cleanup()
    def put(self, name, data):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);self.files[name]=sha(data)
    def obj(self,name,data): self.put(name,enc(data))
    def hash(self,name):return self.files[name]
    def read(self,name):return json.loads((self.root/name).read_text())
    def pin(self):
        data=enc({'schema_version':1,'mode':'synthetic','files':self.files});(self.root/'packet.json').write_bytes(data);return sha(data)
    def verify(self):return portable.verify(self.root,self.pin())
    def test_valid_and_unpinned(self):
        result=self.verify();self.assertEqual(result['actual_approval'],'Not run');self.assertEqual(result['verdict'],'Ready for human review')
        with self.assertRaisesRegex(ValueError,'packet SHA-256 mismatch'):portable.verify(self.root,'0'*64)
    def test_changed_bytes_rejected(self):
        pin=self.pin();(self.root/'fixture/prd.md').write_text('changed')
        with self.assertRaisesRegex(ValueError,'packet file SHA-256 mismatch'):portable.verify(self.root,pin)
    def test_repinned_mismatches_are_rejected(self):
        for path,modify in [
            ('decision.json',lambda x:x.update(rollback_target_manifest_fingerprint='0'*64)),
            ('dry/G4-A-restored-rollback_fixture.json',lambda x:x.update(stdout=json.dumps({'active':'A','fingerprint':'0'*64,'commit':self.commit}))),
            ('dry/G3-manifest-A.json',lambda x:x.update(commit='3'*40)),
            ('fixture/pin.json',lambda x:x['compensation']['confirmation'].update(state='revoked')),
        ]:
            with self.subTest(path=path):
                original=(self.root/path).read_bytes(); modified=json.loads(original);modify(modified);self.obj(path,modified)
                with self.assertRaises((ValueError,KeyError)):self.verify()
                self.put(path,original)

    def test_revoked_confirmation_rejected_even_after_repinning_reports(self):
        registry=self.read('fixture/pin.json')
        registry['compensation']['confirmation']['state']='revoked'
        self.obj('fixture/pin.json',registry)
        ci=self.read('fixture/review/ci-review.json');ci['pin_registry_sha256']=self.hash('fixture/pin.json')
        self.obj('fixture/review/ci-review.json',ci)
        decision=self.read('decision.json');decision['ci_review_sha256']=self.hash('fixture/review/ci-review.json')
        self.obj('decision.json',decision)
        with self.assertRaisesRegex(ValueError,'HITL or compensation'):
            self.verify()

    def test_rejects_path_escape_and_live_mode(self):
        self.files['../outside.txt']='0'*64
        with self.assertRaisesRegex(ValueError,'invalid packet path'):
            self.verify()
        del self.files['../outside.txt']
        decision=self.read('decision.json');decision['mode']='live';self.obj('decision.json',decision)
        with self.assertRaisesRegex(ValueError,'live records are not supported'):
            self.verify()

if __name__ == '__main__':unittest.main()

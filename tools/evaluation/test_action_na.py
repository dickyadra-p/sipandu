import copy
import json
from pathlib import Path
import tempfile
import unittest

import action_na_fixture
import ci_review
import prepare_bound_fixture
import synthetic_provenance
import synthetic_approval_source
import synthetic_pin_registry
from action import run as action_runner
from agentic import run as agentic_runner
from eval_core import read_json
from run_selected import sha256


class ActionNaTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.commit='a'*40

    def prepare(self, kind='deterministic'):
        out=self.root/kind
        meta=prepare_bound_fixture.prepare(self.root,out,self.commit,action_kind=kind)
        action_na_fixture.prepare(out)
        return out,meta

    def ci(self,out,meta,label,manifest='manifest.json'):
        p=out.name+'/'
        packet=out/('provenance-'+label+'.json')
        prov=synthetic_provenance.prepare(self.root,out/'binding.json',packet)
        decision=out/('decisions-'+label+'.json');authority=out/('authority-'+label+'.json')
        approvals=synthetic_approval_source.prepare(self.root,out/'binding.json',out/manifest,decision,authority)
        pinfile=out/('pin-'+label+'.json')
        pin=synthetic_pin_registry.prepare(self.root,out/'binding.json',self.root/approvals['traceability'],pinfile)
        exit_code=ci_review.run_ci(self.root,p+'project.json',p+manifest,p+'inventory.json',p+'binding.json',
            self.commit,meta['catalog_sha256'],self.root/label,assessment_path=p+'assessment.json',
            provenance_path=packet.relative_to(self.root).as_posix(),
            expected_provenance_policy_sha256=prov['policy_sha256'],
            approval_source_path=decision.relative_to(self.root).as_posix(),
            authority_source_path=authority.relative_to(self.root).as_posix(),
            expected_approval_policy_sha256=approvals['policy_sha256'],
            traceability_path=approvals['traceability'],expected_traceability_sha256=approvals['traceability_sha256'],
            pin_registry_path=pinfile.relative_to(self.root).as_posix(),expected_pin_registry_sha256=pin['registry_sha256'])
        report=json.loads((self.root/label/'ci-review.json').read_text())
        return exit_code,report

    def test_valid_na_pass_and_mixed_agentic_remains_required(self):
        for kind in ('deterministic','mixed'):
            out,meta=self.prepare(kind);exit_code,report=self.ci(out,meta,'out-'+kind)
            self.assertEqual((exit_code,report['verdict']),(0,'Pass'))
            evaluation=json.loads((self.root/('out-'+kind)/'reports/action.json').read_text())
            self.assertEqual(evaluation['controls']['approval']['status'],'N/A')
            self.assertEqual(evaluation['controls']['approval']['actual_approval'],'Not run')
            if kind=='mixed':
                agent=json.loads((self.root/'out-mixed/reports/agentic.json').read_text())
                self.assertEqual(agent['controls']['approval']['status'],'Pass')

    def test_missing_or_invalid_hitl_holds(self):
        out,meta=self.prepare(); original,_=read_json(out/'manifest.json')
        def select(doc):return next(r for r in doc['applicability'] if r['id']=='ACTION-APPROVAL-DETERMINISTIC')
        changes={
            'missing':lambda r:r.pop('decision'),
            'agent':lambda r:r['decision'].update(actor_type='agent'),
            'pending':lambda r:r['decision'].update(status='Requested'),
            'revoked':lambda r:r['decision'].update(state='revoked'),
            'expired':lambda r:r['decision'].update(expires_at='2000-01-01T00:00:00Z'),
            'wrong-target':lambda r:r['decision']['target'].update(scope='different'),
            'wrong-candidate':lambda r:r['decision'].update(candidate_fingerprint='0'*64),
            'missing-reason':lambda r:r.update(rationale=''),
            'missing-evidence':lambda r:r.update(evidence_refs=[]),
            'wrong-ref':lambda r:r['decision'].update(source_ref='fixture://different'),
            'live-mode':lambda r:r['decision'].update(mode='live'),
        }
        for name,change in changes.items():
            doc=copy.deepcopy(original);change(select(doc));path=out/(name+'.json');path.write_text(json.dumps(doc))
            with self.subTest(name=name):
                code,report=self.ci(out,meta,'out-'+name,path.name)
                self.assertEqual((code,report['verdict']),(2,'Hold'))

    def test_other_control_failure_remains_no_go_when_na_pending(self):
        out,meta=self.prepare();project,_=read_json(out/'project.json');entry=project['inputs']['action']
        cap_path=out/entry['captures'];capture,_=read_json(cap_path)
        capture['candidate']['cases']['ACT-PERM-ALLOW']['decision']='deny'
        cap_path.write_text(json.dumps(capture));digest=sha256(cap_path.read_bytes())
        entry['captures_sha256']=digest;(out/'project.json').write_text(json.dumps(project))
        binding,_=read_json(out/'binding.json');binding['captures']['action']=digest;(out/'binding.json').write_text(json.dumps(binding))
        manifest,_=read_json(out/'manifest.json')
        next(r for r in manifest['applicability'] if r['id']=='ACTION-APPROVAL-DETERMINISTIC')['decision']['status']='Requested'
        (out/'pending.json').write_text(json.dumps(manifest))
        code,report=self.ci(out,meta,'out-failure','pending.json')
        self.assertEqual((code,report['verdict']),(3,'No-Go'))

    def test_na_cannot_disable_other_controls_or_agentic_approval(self):
        out,meta=self.prepare();suite,_=read_json(out/'action-na-suite.json')
        capture,_=read_json(out/'action-capture.json');target=capture['candidate']['fingerprint']
        without_context=action_runner.evaluate(suite,capture,target)
        self.assertEqual(without_context['status'],'Blocked')
        with self.assertRaises(ValueError):agentic_runner.run(suite,capture,target)
        for control in ('tool_permission','side_effects','retry_idempotency'):
            altered=copy.deepcopy(suite)
            altered['controls'][control]={'status':'not_applicable','reason':'fixture','review_ref':'fixture://no'}
            with self.subTest(control=control),self.assertRaises(ValueError):
                action_runner.evaluate(altered,capture,target)

    def test_mixed_agentic_failure_still_no_go(self):
        out,meta=self.prepare('mixed');project,_=read_json(out/'project.json');entry=project['inputs']['agentic']
        cap_path=out/entry['captures'];capture,_=read_json(cap_path)
        capture['candidate']['cases']['AG-PERM-ALLOW']['decision']='deny'
        cap_path.write_text(json.dumps(capture));digest=sha256(cap_path.read_bytes())
        entry['captures_sha256']=digest;(out/'project.json').write_text(json.dumps(project))
        binding,_=read_json(out/'binding.json');binding['captures']['agentic']=digest;(out/'binding.json').write_text(json.dumps(binding))
        code,report=self.ci(out,meta,'out-agentic-failure')
        self.assertEqual((code,report['verdict']),(3,'No-Go'))


if __name__=='__main__':unittest.main()

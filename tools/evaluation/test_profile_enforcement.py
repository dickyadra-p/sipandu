import copy
import json
from pathlib import Path
import tempfile
import unittest

import ci_review
import prepare_bound_fixture
import synthetic_provenance
import synthetic_approval_source
import synthetic_pin_registry
from eval_core import read_json
from run_selected import sha256


class ProfileEnforcementTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); self.commit = 'a' * 40

    def build(self, kind):
        out = self.root / kind
        meta = prepare_bound_fixture.prepare(self.root, out, self.commit, action_kind=kind)
        return out, meta

    def run_case(self, out, meta, label, assessment='assessment.json'):
        prefix = out.name + '/'
        packet = out / ('provenance-' + label + '.json')
        prov = synthetic_provenance.prepare(self.root, out/'binding.json', packet)
        decision=out/('decisions-'+label+'.json');authority=out/('authority-'+label+'.json')
        approvals=synthetic_approval_source.prepare(self.root,out/'binding.json',out/'manifest.json',decision,authority)
        pinfile=out/('pin-'+label+'.json')
        pin=synthetic_pin_registry.prepare(self.root,out/'binding.json',self.root/approvals['traceability'],pinfile)
        result = ci_review.run_ci(self.root, prefix+'project.json', prefix+'manifest.json',
            prefix+'inventory.json', prefix+'binding.json', self.commit, meta['catalog_sha256'],
            self.root/label, assessment_path=(prefix+assessment if assessment else ''),
            provenance_path=packet.relative_to(self.root).as_posix(),
            expected_provenance_policy_sha256=prov['policy_sha256'],
            approval_source_path=decision.relative_to(self.root).as_posix(),
            authority_source_path=authority.relative_to(self.root).as_posix(),
            expected_approval_policy_sha256=approvals['policy_sha256'],
            traceability_path=approvals['traceability'],expected_traceability_sha256=approvals['traceability_sha256'],
            pin_registry_path=pinfile.relative_to(self.root).as_posix(),expected_pin_registry_sha256=pin['registry_sha256'])
        return result, json.loads((self.root/label/'ci-review.json').read_text())

    def edit(self, path, f):
        data, _ = read_json(path); f(data); path.write_text(json.dumps(data, indent=2)+'\n')

    def test_deterministic_agentic_and_mixed_pass(self):
        for kind in ('deterministic', 'agentic', 'mixed'):
            with self.subTest(kind=kind):
                out, meta = self.build(kind)
                result, review = self.run_case(out, meta, 'run-'+kind)
                self.assertEqual((result, review['verdict']), (0, 'Pass'))
                self.assertEqual(review['profile_assessment_verdict'], 'Ready for review')
                self.assertEqual(review['actual_release_approval'], 'Not run')

    def test_omission_unknown_conflict_target_and_behavior_hold(self):
        out, meta = self.build('deterministic')
        original, _ = read_json(out/'assessment.json')
        changes = {
            'omitted': lambda x: x['profiles'].pop('PROF-GEN'),
            'unknown': lambda x: x['profiles']['PROF-GEN'].update(state='unknown'),
            'conflict': lambda x: x['profiles']['PROF-GEN'].update(state='triggered'),
            'target': lambda x: x['target'].update(scope='other'),
            'missing-source': lambda x: x['profiles']['PROF-GEN'].update(source_refs=[]),
            'agentic-without-suite': lambda x: x['action_behavior'].update(kind='agentic'),
            'mixed-without-suite': lambda x: x['action_behavior'].update(kind='mixed'),
            'unknown-action': lambda x: x['action_behavior'].update(kind='unknown'),
        }
        for name, change in changes.items():
            data=copy.deepcopy(original);change(data);(out/(name+'.json')).write_text(json.dumps(data))
            with self.subTest(name=name):
                result,review=self.run_case(out,meta,'run-'+name,name+'.json')
                self.assertEqual((result,review['verdict']),(2,'Hold'))
        self.assertEqual(self.run_case(out,meta,'run-missing','')[0],2)

    def test_bound_action_failure_is_no_go_even_if_assessment_missing(self):
        out,meta=self.build('deterministic')
        project,_=read_json(out/'project.json');entry=project['inputs']['action']
        capture=out/entry['captures']
        self.edit(capture,lambda c: c['candidate']['cases']['ACT-PERM-ALLOW'].update(decision='deny'))
        digest=sha256(capture.read_bytes());entry['captures_sha256']=digest
        (out/'project.json').write_text(json.dumps(project))
        self.edit(out/'binding.json',lambda b: b['captures'].update(action=digest))
        for label,assessment in [('valid','assessment.json'),('missing','')]:
            with self.subTest(label=label):
                result,review=self.run_case(out,meta,'run-fail-'+label,assessment)
                self.assertEqual((result,review['verdict']),(3,'No-Go'))


if __name__=='__main__': unittest.main()

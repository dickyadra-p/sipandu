import copy
import json
from pathlib import Path
import unittest
import tempfile
import subprocess
import sys
import profile_mapper
import ci_review

ROOT = Path(__file__).resolve().parents[2]

class ProfileMapperTest(unittest.TestCase):
    def setUp(self):
        self.target = json.loads((ROOT / 'tools/evaluation/demo/onboarding/release-target.json').read_text())
        self.assessment = {'schema_version': 1, 'profiles': {p: {'state': 'triggered' if p == 'PROF-RAG' else 'not_triggered', 'reason': 'synthetic fixture', 'source_refs': ['fixture://scope']} for p in profile_mapper.PROFILES}}

    def test_rag_proposal_is_never_approval(self):
        r = profile_mapper.propose(self.target, self.assessment)
        ids = {x['id'] for x in r['proposed_checks']}
        self.assertEqual(r['status'], 'Review required')
        self.assertEqual(r['approval'], 'Not run')
        self.assertTrue({'CTRL-01', 'CTRL-06', 'RAG-ACCESS', 'RAG-ISOLATION', 'RAG-CITATION'} <= ids)
        self.assertFalse(any(x.startswith('ACTION-') for x in ids))
        self.assertTrue({'INF-VERSION', 'HARNESS-ISOLATION'} <= ids)
        self.assertTrue(all(x['status'] == 'TBD' for x in r['proposed_checks'] if x['profile'] != 'minimum'))

    def test_unknown_profile_holds_and_preserves_possible_checks(self):
        self.assessment['profiles']['PROF-ACTION']['state'] = 'unknown'
        r = profile_mapper.propose(self.target, self.assessment)
        self.assertEqual(r['status'], 'Hold')
        self.assertIn('ACTION-EFFECT', {x['id'] for x in r['proposed_checks']})

    def test_mismatch_and_missing_sources_hold(self):
        self.assessment['profiles']['PROF-SENSITIVE']['state'] = 'triggered'
        self.assessment['profiles']['PROF-RAG']['source_refs'] = []
        r = profile_mapper.propose(self.target, self.assessment)
        self.assertEqual(r['status'], 'Hold')
        self.assertTrue(any('absent from target' in x for x in r['issues']))
        self.assertTrue(any('references missing' in x for x in r['issues']))

    def test_missing_profile_is_hold_and_unknown_profile_rejected(self):
        self.assessment['profiles'].pop('PROF-GEN')
        self.assertEqual(profile_mapper.propose(self.target, self.assessment)['status'], 'Hold')
        self.assessment['profiles']['PROF-UNKNOWN'] = {}
        with self.assertRaises(ValueError):
            profile_mapper.propose(self.target, self.assessment)

    def test_proposal_is_not_accepted_as_ci_inventory(self):
        proposal = profile_mapper.propose(self.target, self.assessment)
        with self.assertRaises(ValueError):
            ci_review.verify_inventory(proposal, {'applicability': []}, self.target, proposal['target'], '0' * 64)

    def test_unknown_suite_fails_closed(self):
        self.target['required_suites']['unrecognized-suite'] = {}
        with self.assertRaises(ValueError):
            profile_mapper.propose(self.target, self.assessment)

    def test_cli_requires_new_output(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            target = temp / 'target.json'
            assessment = temp / 'assessment.json'
            output = temp / 'proposal.json'
            target.write_text(json.dumps(self.target))
            assessment.write_text(json.dumps(self.assessment))
            cmd = [sys.executable, str(ROOT / 'tools/evaluation/profile_mapper.py'), '--target', str(target), '--assessment', str(assessment), '--output', str(output)]
            first = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0)
            saved = output.read_bytes()
            self.assertEqual(json.loads(saved)['approval'], 'Not run')
            second = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(second.returncode, 2)
            self.assertEqual(output.read_bytes(), saved)

    def test_each_profile_contributes_topics(self):
        for profile in profile_mapper.PROFILES:
            with self.subTest(profile=profile):
                assessment = copy.deepcopy(self.assessment)
                target = copy.deepcopy(self.target)
                for name in profile_mapper.PROFILES:
                    assessment['profiles'][name]['state'] = 'triggered' if name == profile else 'not_triggered'
                target['active_profiles'] = [profile]
                result = profile_mapper.propose(target, assessment)
                self.assertEqual(result['status'], 'Review required')
                self.assertTrue(any(x['profile'] == profile for x in result['proposed_checks']))

    def test_ml_suite_contributes_topics(self):
        self.target['required_suites']['ml_dl'] = {'synthetic': 'selection only'}
        result = profile_mapper.propose(self.target, self.assessment)
        self.assertTrue({'ML-LINEAGE', 'ML-SPLIT', 'ML-METRICS'} <= {x['id'] for x in result['proposed_checks']})

    def test_multi_profile_union_and_scope_changes_fingerprint(self):
        self.assessment['profiles']['PROF-ACTION']['state'] = 'triggered'
        self.target['active_profiles'].append('PROF-ACTION')
        a = profile_mapper.propose(self.target, self.assessment)
        self.assertEqual(a['status'], 'Review required')
        self.assertIn('ACTION-PERMISSION', {x['id'] for x in a['proposed_checks']})
        changed = copy.deepcopy(self.target)
        changed['scope'] = 'different'
        self.assertNotEqual(a['target']['revision'], profile_mapper.propose(changed, self.assessment)['target']['revision'])

if __name__ == '__main__':
    unittest.main()

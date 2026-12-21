"""Evaluate deterministic action captures using shared permission and effect checks."""
import hashlib
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

ENTRYPOINT = Path(__file__).resolve()
sys.path.insert(0, str(ENTRYPOINT.parents[1]))
from eval_core import run_cli, read_json, overall_status
from agentic import run as action_core
sys.path.insert(0, str(ENTRYPOINT.parents[2]))
from consistency_check import applicability_issues
from gate_check import instant

DEMO = ENTRYPOINT.parent / 'demo'


def evaluate(suite, captures, target, manifest_path=None, gate_target_path=None, reviewed_at=None):
    result = action_core.run(suite, captures, target, allow_approval_na=True)
    config = suite['controls']['approval']
    if config['status'] == 'not_applicable':
        issues = []
        try:
            if captures.get('mode') != 'synthetic':
                raise ValueError('N/A verification supports synthetic mode only')
            manifest, _ = read_json(manifest_path)
            gate_target, _ = read_json(gate_target_path)
            records = [r for r in manifest.get('applicability', []) if isinstance(r, dict) and r.get('id') == 'ACTION-APPROVAL-DETERMINISTIC']
            if len(records) != 1 or records[0].get('status') != 'N/A':
                raise ValueError('exactly one deterministic ACTION-APPROVAL N/A record required')
            record = records[0]
            now = instant(reviewed_at) if reviewed_at else datetime.now(timezone.utc)
            issues.extend(applicability_issues([record], 'synthetic', gate_target, now))
            decision = record.get('decision', {})
            if not isinstance(decision, dict) or decision.get('candidate_fingerprint') != target:
                issues.append('decision candidate fingerprint mismatch')
            if config['reason'] != record.get('rationale') or config['review_ref'] != decision.get('source_ref'):
                issues.append('suite and applicability decision differ')
            if not isinstance(decision.get('source_ref'), str) or not decision['source_ref'].startswith('fixture://'):
                issues.append('synthetic decision source required')
            if any(not isinstance(x, str) or not x.startswith('fixture://') for x in record.get('evidence_refs', [])):
                issues.append('synthetic evidence sources required')
        except (OSError, ValueError, TypeError, AttributeError, RecursionError) as error:
            issues.append(str(error))
        result['controls']['approval'] = {'status': 'Blocked' if issues else 'N/A',
            'reason': config['reason'], 'review_ref': config['review_ref'], 'issues': issues,
            'actual_approval': 'Not run'}
        result['status'] = overall_status([*result['controls'].values(), result['baseline_actions']])
    result['action_core_sha256'] = hashlib.sha256(Path(action_core.__file__).read_bytes()).hexdigest()
    result['na_validator_sha256'] = hashlib.sha256((ENTRYPOINT.parents[2]/'consistency_check.py').read_bytes()).hexdigest()
    result['na_gate_sha256'] = hashlib.sha256((ENTRYPOINT.parents[2]/'gate_check.py').read_bytes()).hexdigest()
    return result


def main():
    extra = argparse.ArgumentParser(add_help=False)
    extra.add_argument('--applicability-manifest', type=Path)
    extra.add_argument('--gate-target', type=Path)
    extra.add_argument('--review-at')
    args, remaining = extra.parse_known_args()
    sys.argv[1:] = remaining
    def run(suite, captures, target):
        return evaluate(suite, captures, target, args.applicability_manifest, args.gate_target, args.review_at)
    return run_cli(run, DEMO,
                   lambda: hashlib.sha256((DEMO / 'capture.txt').read_bytes()).hexdigest(),
                   ENTRYPOINT, 'RUN-ACTION-', __doc__)


if __name__ == '__main__':
    sys.exit(main())

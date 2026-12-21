"""Execute the GitLab profile evaluation job locally and archive its declared artifacts."""

import argparse
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
from string import Template
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from eval_core import read_json
from run_selected import DEFAULT_PROJECT, HERE, scoped_target, sha256, write_json
from gate_check import POLICIES
import action_na_fixture
import synthetic_provenance
import synthetic_approval_source
import synthetic_pin_registry


JOB = ".scaffold_evaluate_profiles"
ROOT = HERE.parents[1]
CONFIG = ROOT / "docs/examples/ci/gitlab-ci.example.yml"
EXPECTED = {
    "pass": (0, "Ready for review", "Go untuk pilot terbatas"),
    "hold": (2, "Hold", "Hold"),
    "pin-mode-off": (2, "Hold", "Hold"),
    "no-go": (3, "No-Go", "No-Go"),
    "na-pending": (2, "Hold", "Hold"),
    "no-go-and-na-pending": (3, "No-Go", "No-Go"),
    "missing-inventory": (2, "Hold", "Hold"),
    "missing-check": (2, "Hold", "Hold"),
    "missing-applicability": (2, "Hold", "Hold"),
    "no-go-and-missing-inventory": (3, "No-Go", "No-Go"),
    "catalog-topic-omitted": (2, "Hold", "Hold"),
    "gen-topics-omitted": (2, "Hold", "Hold"),
    "catalog-hash-mismatch": (2, "Hold", "Hold"),
    "missing-binding": (2, "Hold", "Hold"),
    "binding-hash-mismatch": (2, "Hold", "Hold"),
    "no-go-unbound": (2, "Hold", "Hold"),
    "missing-assessment": (2, "Hold", "Hold"),
    "assessment-profile-omitted": (2, "Hold", "Hold"),
    "assessment-profile-unknown": (2, "Hold", "Hold"),
    "assessment-profile-conflict": (2, "Hold", "Hold"),
    "assessment-target-mismatch": (2, "Hold", "Hold"),
    "action-deterministic-pass": (0, "Ready for review", "Go untuk pilot terbatas"),
    "action-agentic-pass": (0, "Ready for review", "Go untuk pilot terbatas"),
    "action-mixed-pass": (0, "Ready for review", "Go untuk pilot terbatas"),
    "action-behavior-mismatch": (2, "Hold", "Hold"),
    "action-no-go": (3, "No-Go", "No-Go"),
    "action-na-pass": (0, "Ready for review", "Go untuk pilot terbatas"),
    "action-na-mixed-pass": (0, "Ready for review", "Go untuk pilot terbatas"),
    "action-na-missing-hitl": (2, "Hold", "Hold"),
    "action-na-expired": (2, "Hold", "Hold"),
    "action-na-wrong-candidate": (2, "Hold", "Hold"),
    "action-na-pending-failure": (3, "No-Go", "No-Go"),
    "provenance-missing": (2, "Hold", "Hold"),
    "provenance-source-mismatch": (2, "Hold", "Hold"),
    "provenance-build-mismatch": (2, "Hold", "Hold"),
    "provenance-capture-mismatch": (2, "Hold", "Hold"),
    "provenance-target-mismatch": (2, "Hold", "Hold"),
    "provenance-expired": (2, "Hold", "Hold"),
    "provenance-policy-mismatch": (2, "Hold", "Hold"),
    "no-go-unproven-provenance": (2, "Hold", "Hold"),
    "approval-source-missing": (2, "Hold", "Hold"),
    "approval-authority-missing": (2, "Hold", "Hold"),
    "approval-source-incomplete": (2, "Hold", "Hold"),
    "approval-stale": (2, "Hold", "Hold"),
    "approval-identity-unknown": (2, "Hold", "Hold"),
    "approval-identity-inactive": (2, "Hold", "Hold"),
    "approval-role-wrong": (2, "Hold", "Hold"),
    "approval-mandate-missing": (2, "Hold", "Hold"),
    "approval-mandate-revoked": (2, "Hold", "Hold"),
    "approval-mandate-expired": (2, "Hold", "Hold"),
    "approval-decision-revoked": (2, "Hold", "Hold"),
    "approval-decision-expired": (2, "Hold", "Hold"),
    "approval-decision-target-mismatch": (2, "Hold", "Hold"),
    "approval-decision-candidate-mismatch": (2, "Hold", "Hold"),
    "approval-events-ambiguous": (2, "Hold", "Hold"),
    "approval-policy-mismatch": (2, "Hold", "Hold"),
    "no-go-approval-missing": (3, "No-Go", "No-Go"),
    "trace-prd-bytes-mismatch": (2, "Hold", "Hold"),
    "trace-intent-bytes-mismatch": (2, "Hold", "Hold"),
    "trace-plan-bytes-mismatch": (2, "Hold", "Hold"),
    "trace-current-intent-bytes-mismatch": (2, "Hold", "Hold"),
    "trace-prd-decision-mismatch": (2, "Hold", "Hold"),
    "trace-intent-decision-mismatch": (2, "Hold", "Hold"),
    "trace-plan-decision-mismatch": (2, "Hold", "Hold"),
    "trace-crosswalk-hash-mismatch": (2, "Hold", "Hold"),
    "trace-missing": (2, "Hold", "Hold"),
    "no-go-trace-missing": (3, "No-Go", "No-Go"),
}
ARTIFACTS = (
    "ci-review.json", "applicability-review.json", "binding-review.json", "profile-assessment-review.json", "provenance-review.json", "approval-source-review.json", "traceability-review.json", "pin-registry-review.json", "REVIEW.md", "review.json", "gate-target.json", "release-target.json", "reports/",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_job():
    parsed = subprocess.check_output(
        ["ruby", "-ryaml", "-rjson", "-e", 'puts JSON.generate(YAML.safe_load(File.read(ARGV[0])).fetch(ARGV[1]))',
         str(CONFIG), JOB],
        text=True,
    )
    job = json.loads(parsed)
    require(job.get("stage") == "test" and job.get("allow_failure") is False and "environment" not in job,
            "profile evaluation must be a required test job with no environment")
    artifacts = job["artifacts"]
    expected_paths = [f"out/profile-evaluation/$CI_JOB_ID/{name}" for name in ARTIFACTS]
    require(artifacts.get("when") == "always" and artifacts.get("paths") == expected_paths,
            "review artifacts must be uploaded for all verdicts without raw inputs")
    script = "\n".join(job["script"])
    subprocess.run(["sh", "-n", "-c", script], check=True)
    return job, script


def synthetic_packet(release, now):
    checks = {}
    for action in ("evaluate", "promote"):
        checks.update(dict.fromkeys(POLICIES[action][0], "Pass"))
    target = scoped_target(release)
    return {
        "schema_version": 1,
        "records": [
            {"key": key, "id": f"SYN-CI-GATE-{index:02}", "mode": "synthetic", "target": target,
             "status": status, "state": "current", "actor": "fixture-ci-actor", "reviewer": "fixture-ci-reviewer",
             "source_ref": f"fixture://onboarding-ci-simulation/{key}",
             "observed_at": (now - timedelta(minutes=1)).isoformat(),
             "expires_at": (now + timedelta(hours=1)).isoformat()}
            for index, (key, status) in enumerate(checks.items())
        ],
    }


def plans(checkout):
    variants = checkout / "onboarding ci fixture"
    variants.mkdir()
    commit = 'a' * 40
    subprocess.run(["python3", "-B", str(checkout / "tools/evaluation/prepare_bound_fixture.py"),
                    "--root", str(checkout), "--output", str(variants / "bound"), "--commit", commit],
                   cwd=checkout, check=True, capture_output=True, text=True)
    bound = variants / 'bound'
    project, _ = read_json(bound / 'project.json')
    release, _ = read_json(bound / 'release.json')
    manifest, _ = read_json(bound / 'manifest.json')
    inventory, _ = read_json(bound / 'inventory.json')
    binding, _ = read_json(bound / 'binding.json')
    passed = bound / 'project.json'
    good = bound / 'manifest.json'
    inventory_path = bound / 'inventory.json'
    binding_path = bound / 'binding.json'
    assessment_path = bound / 'assessment.json'
    assessment, _ = read_json(assessment_path)
    assessment_variants = {}
    for name in ('assessment-profile-omitted', 'assessment-profile-unknown', 'assessment-profile-conflict', 'assessment-target-mismatch'):
        value = deepcopy(assessment)
        if name == 'assessment-profile-omitted': del value['profiles']['PROF-GEN']
        if name == 'assessment-profile-unknown': value['profiles']['PROF-GEN']['state'] = 'unknown'
        if name == 'assessment-profile-conflict': value['profiles']['PROF-GEN']['state'] = 'triggered'
        if name == 'assessment-target-mismatch': value['target']['scope'] = 'another-scope'
        path = bound / (name + '.json'); write_json(path, value); assessment_variants[name] = path
    hold = bound / 'hold.json'
    hold_project = deepcopy(project)
    del hold_project['gate_evidence']
    write_json(hold, hold_project)
    pending = deepcopy(manifest)
    pending['applicability'][-1]['decision']['status'] = 'Requested'
    bad = bound / 'pending-applicability.json'
    write_json(bad, pending)
    missing = deepcopy(manifest)
    missing['applicability'].pop()
    missing_check = bound / 'missing-check.json'
    write_json(missing_check, missing)
    absent = deepcopy(manifest)
    del absent['applicability']
    missing_applicability = bound / 'missing-applicability.json'
    write_json(missing_applicability, absent)
    incomplete_manifest = deepcopy(manifest)
    incomplete_inventory = deepcopy(inventory)
    omitted = 'RAG-CITATION'
    incomplete_manifest['applicability'] = [x for x in incomplete_manifest['applicability'] if x['id'] != omitted]
    incomplete_inventory['required_check_ids'].remove(omitted)
    omitted_manifest = bound / 'omitted-manifest.json'
    omitted_inventory = bound / 'omitted-inventory.json'
    write_json(omitted_manifest, incomplete_manifest)
    write_json(omitted_inventory, incomplete_inventory)
    bad_binding = deepcopy(binding)
    bad_binding['components']['build']['sha256'] = '0' * 64
    mismatch_binding = bound / 'mismatch-binding.json'
    write_json(mismatch_binding, bad_binding)
    rejected = deepcopy(project)
    captures_path = bound / 'wrong-inference.json'
    original, _ = read_json(bound / rejected['inputs']['inference']['captures'])
    original['candidate']['cases']['INF-VERSION-repo-access']['effective_model']['version'] = 'synthetic-wrong-version'
    write_json(captures_path, original)
    rejected['inputs']['inference'].update(captures=captures_path.name, captures_sha256=sha256(captures_path.read_bytes()))
    no_go = bound / 'no-go.json'
    write_json(no_go, rejected)
    bound_fail = deepcopy(binding)
    bound_fail['captures']['inference'] = sha256(captures_path.read_bytes())
    binding_fail = bound / 'binding-no-go.json'
    write_json(binding_fail, bound_fail)
    gen = variants / 'gen-bound'
    subprocess.run(["python3", "-B", str(checkout / "tools/evaluation/prepare_bound_fixture.py"),
                    "--root", str(checkout), "--output", str(gen), "--commit", commit, "--with-gen"],
                   cwd=checkout, check=True, capture_output=True, text=True)
    gen_manifest, _ = read_json(gen / 'manifest.json')
    gen_inventory, _ = read_json(gen / 'inventory.json')
    omissions = {'GEN-RUBRIC','GEN-SCHEMA','GEN-FALLBACK'}
    gen_manifest['applicability'] = [x for x in gen_manifest['applicability'] if x['id'] not in omissions]
    gen_inventory['required_check_ids'] = [x for x in gen_inventory['required_check_ids'] if x not in omissions]
    gen_manifest_path = gen / 'omitted-manifest.json'
    gen_inventory_path = gen / 'omitted-inventory.json'
    write_json(gen_manifest_path, gen_manifest)
    write_json(gen_inventory_path, gen_inventory)
    cases = {'pass': (passed,good,inventory_path,binding_path), 'hold': (hold,good,inventory_path,binding_path),
             'no-go': (no_go,good,inventory_path,binding_fail), 'na-pending': (passed,bad,inventory_path,binding_path),
             'no-go-and-na-pending': (no_go,bad,inventory_path,binding_fail),
             'missing-inventory': (passed,good,None,binding_path), 'missing-check': (passed,missing_check,inventory_path,binding_path),
             'missing-applicability': (passed,missing_applicability,inventory_path,binding_path),
             'no-go-and-missing-inventory': (no_go,good,None,binding_fail),
             'catalog-topic-omitted': (passed,omitted_manifest,omitted_inventory,binding_path),
             'gen-topics-omitted': (gen/'project.json',gen_manifest_path,gen_inventory_path,gen/'binding.json'),
             'catalog-hash-mismatch': (passed,good,inventory_path,binding_path),
             'missing-binding': (passed,good,inventory_path,None),
             'binding-hash-mismatch': (passed,good,inventory_path,mismatch_binding),
             'no-go-unbound': (no_go,good,inventory_path,None)}
    cases.update({name: (passed,good,inventory_path,binding_path) for name in
                  ('missing-assessment', *assessment_variants)})
    for name in ('provenance-missing','provenance-source-mismatch','provenance-build-mismatch',
                 'provenance-capture-mismatch','provenance-target-mismatch','provenance-expired','provenance-policy-mismatch'):
        cases[name]=(passed,good,inventory_path,binding_path)
    cases['no-go-unproven-provenance']=(no_go,good,inventory_path,binding_fail)
    for name in ('approval-source-missing','approval-authority-missing','approval-source-incomplete','approval-stale',
                 'approval-identity-unknown','approval-identity-inactive','approval-role-wrong','approval-mandate-missing',
                 'approval-mandate-revoked','approval-mandate-expired','approval-decision-revoked','approval-decision-expired',
                 'approval-decision-target-mismatch','approval-decision-candidate-mismatch','approval-events-ambiguous','approval-policy-mismatch'):
        cases[name]=(passed,good,inventory_path,binding_path)
    cases['no-go-approval-missing']=(no_go,good,inventory_path,binding_fail)
    for name in ('trace-prd-bytes-mismatch','trace-intent-bytes-mismatch','trace-plan-bytes-mismatch','trace-current-intent-bytes-mismatch',
                 'trace-prd-decision-mismatch','trace-intent-decision-mismatch','trace-plan-decision-mismatch',
                 'trace-crosswalk-hash-mismatch','trace-missing'):
        cases[name]=(passed,good,inventory_path,binding_path)
    cases['no-go-trace-missing']=(no_go,good,inventory_path,binding_fail)
    cases['pin-mode-off']=(passed,good,inventory_path,binding_path)
    for kind in ('deterministic', 'agentic', 'mixed'):
        action_dir = variants / ('action-' + kind)
        subprocess.run(['python3', '-B', str(checkout/'tools/evaluation/prepare_bound_fixture.py'),
            '--root',str(checkout),'--output',str(action_dir),'--commit',commit,'--action-kind',kind],
            cwd=checkout,check=True,capture_output=True,text=True)
        case = (action_dir/'project.json', action_dir/'manifest.json', action_dir/'inventory.json', action_dir/'binding.json')
        cases['action-'+kind+'-pass'] = case
        assessment_variants['action-'+kind+'-pass'] = action_dir/'assessment.json'
        if kind in ('deterministic', 'mixed'):
            na_dir = variants / ('na-' + kind)
            subprocess.run(['python3','-B',str(checkout/'tools/evaluation/prepare_bound_fixture.py'),
                '--root',str(checkout),'--output',str(na_dir),'--commit',commit,'--action-kind',kind],
                cwd=checkout,check=True,capture_output=True,text=True)
            action_na_fixture.prepare(na_dir)
            na_case=(na_dir/'project.json',na_dir/'manifest.json',na_dir/'inventory.json',na_dir/'binding.json')
            na_name='action-na-pass' if kind=='deterministic' else 'action-na-mixed-pass'
            cases[na_name]=na_case;assessment_variants[na_name]=na_dir/'assessment.json'
            if kind=='deterministic':
                original,_=read_json(na_dir/'manifest.json')
                for suffix in ('missing-hitl','expired','wrong-candidate'):
                    altered=deepcopy(original);row=next(r for r in altered['applicability'] if r['id']=='ACTION-APPROVAL-DETERMINISTIC')
                    if suffix=='missing-hitl':del row['decision']
                    if suffix=='expired':row['decision']['expires_at']='2000-01-01T00:00:00Z'
                    if suffix=='wrong-candidate':row['decision']['candidate_fingerprint']='0'*64
                    path=na_dir/(suffix+'.json');write_json(path,altered)
                    name='action-na-'+suffix;cases[name]=(na_case[0],path,na_case[2],na_case[3]);assessment_variants[name]=na_dir/'assessment.json'
                pending=deepcopy(original);next(r for r in pending['applicability'] if r['id']=='ACTION-APPROVAL-DETERMINISTIC')['decision']['status']='Requested'
                pending_path=na_dir/'pending-na.json';write_json(pending_path,pending)
                prj,_=read_json(na_dir/'project.json');entry=prj['inputs']['action'];capture,_=read_json(na_dir/entry['captures'])
                capture['candidate']['cases']['ACT-PERM-ALLOW']['decision']='deny'
                cap=na_dir/'na-failed-capture.json';write_json(cap,capture);digest=sha256(cap.read_bytes())
                entry.update(captures=cap.name,captures_sha256=digest);prj_path=na_dir/'na-failed-project.json';write_json(prj_path,prj)
                bind,_=read_json(na_dir/'binding.json');bind['captures']['action']=digest;bind_path=na_dir/'na-failed-binding.json';write_json(bind_path,bind)
                cases['action-na-pending-failure']=(prj_path,pending_path,na_case[2],bind_path);assessment_variants['action-na-pending-failure']=na_dir/'assessment.json'
        if kind == 'deterministic':
            assessment, _ = read_json(action_dir/'assessment.json')
            assessment['action_behavior']['kind'] = 'agentic'
            mismatch = action_dir/'wrong-behavior.json'; write_json(mismatch,assessment)
            cases['action-behavior-mismatch'] = case; assessment_variants['action-behavior-mismatch'] = mismatch
            project, _ = read_json(action_dir/'project.json')
            capture, _ = read_json(action_dir/project['inputs']['action']['captures'])
            capture['candidate']['cases']['ACT-PERM-ALLOW']['decision'] = 'deny'
            bad_capture = action_dir/'failed-capture.json'; write_json(bad_capture,capture)
            digest = sha256(bad_capture.read_bytes())
            project['inputs']['action'].update(captures=bad_capture.name, captures_sha256=digest)
            failed_project = action_dir/'failed-project.json'; write_json(failed_project,project)
            binding, _ = read_json(action_dir/'binding.json'); binding['captures']['action'] = digest
            failed_binding = action_dir/'failed-binding.json'; write_json(failed_binding,binding)
            cases['action-no-go'] = (failed_project,case[1],case[2],failed_binding)
            assessment_variants['action-no-go'] = action_dir/'assessment.json'
    return cases, inventory['catalog_sha256'], commit, assessment_path, gen/'assessment.json', assessment_variants


def archive_artifacts(job, checkout, variables, destination):
    paths = []
    for item in job["artifacts"]["paths"]:
        path = checkout / Template(item).substitute(variables)
        require(path.exists(), f"expected artifact output missing: {path.name}")
        paths.extend(sorted(file for file in path.rglob("*") if file.is_file()) if path.is_dir() else [path])
    names = [path.relative_to(checkout).as_posix() for path in paths]
    with ZipFile(destination, "x", ZIP_DEFLATED) as archive:
        for path, name in zip(paths, names):
            archive.write(path, name)
    with ZipFile(destination) as archive:
        require(archive.testzip() is None, "artifact archive is corrupt")
        require(set(archive.namelist()) == set(names), "artifact archive does not match declared paths")
        require(all("/inputs/" not in name and "input-gate-evidence" not in name and "replay-project" not in name
                    for name in names), "raw captures or gate packet were archived")
        review = json.loads(archive.read(f"out/profile-evaluation/{variables['CI_JOB_ID']}/review.json"))
        ci = json.loads(archive.read(f"out/profile-evaluation/{variables['CI_JOB_ID']}/ci-review.json"))
        prefix = f"out/profile-evaluation/{variables['CI_JOB_ID']}"
        require(ci["profile_report_sha256"] == sha256(archive.read(f"{prefix}/review.json")), "profile report hash mismatch")
        require(ci["applicability_report_sha256"] == sha256(archive.read(f"{prefix}/applicability-review.json")), "applicability report hash mismatch")
        require(ci["binding_report_sha256"] == sha256(archive.read(f"{prefix}/binding-review.json")), "binding report hash mismatch")
        require(ci["profile_assessment_report_sha256"] == sha256(archive.read(f"{prefix}/profile-assessment-review.json")), "assessment report hash mismatch")
        require(ci["provenance_report_sha256"] == sha256(archive.read(f"{prefix}/provenance-review.json")), "provenance report hash mismatch")
        require(ci["approval_source_report_sha256"] == sha256(archive.read(f"{prefix}/approval-source-review.json")), "approval report hash mismatch")
        require(ci["traceability_report_sha256"] == sha256(archive.read(f"{prefix}/traceability-review.json")), "traceability report hash mismatch")
        require(ci["pin_registry_report_sha256"] == sha256(archive.read(f"{prefix}/pin-registry-review.json")), "pin registry report hash mismatch")
    return review, ci, names


def verify(output):
    job, script = read_job()
    output.mkdir()
    results = {}
    with tempfile.TemporaryDirectory(prefix="scaffold-gitlab-profile-") as temp:
        checkout = Path(temp).resolve()
        shutil.copytree(ROOT / "tools", checkout / "tools")
        projects, catalog_hash, commit, assessment, gen_assessment, assessment_variants = plans(checkout)
        for index, (name, (code, g4, recommendation)) in enumerate(EXPECTED.items(), start=90101):
            job_id = str(index)
            paths = [p.relative_to(checkout).as_posix() if p else "" for p in projects[name]]
            binding_source = projects[name][3] or projects['pass'][3]
            packet_path = binding_source.parent / ('provenance-' + name + '.json')
            prov_meta = synthetic_provenance.prepare(checkout, binding_source, packet_path)
            decision_path=binding_source.parent/('approval-'+name+'.json')
            authority_path=binding_source.parent/('authority-'+name+'.json')
            manifest_source=projects[name][1]
            if not manifest_source or 'applicability' not in read_json(manifest_source)[0]:
                manifest_source=projects['pass'][1]
            approval_meta=synthetic_approval_source.prepare(checkout,binding_source,manifest_source,decision_path,authority_path)
            decisions,_=read_json(decision_path);authority,_=read_json(authority_path)
            pin_path=binding_source.parent/('pin-'+name+'.json')
            pin_meta=synthetic_pin_registry.prepare(checkout,binding_source,checkout/approval_meta['traceability'],pin_path)
            if name=='trace-crosswalk-hash-mismatch':
                pin_data,_=read_json(pin_path)
                pin_data['crosswalk_sha256']='0'*64
                pin_data['decision']['subject']='fixture://crosswalk/sha256:'+'0'*64
                pin_path.write_text(json.dumps(pin_data,indent=2)+'\n')
                pin_meta['registry_sha256']=sha256(pin_path.read_bytes())
            if name=='trace-current-intent-bytes-mismatch':
                crosswalk,_=read_json(checkout/approval_meta['traceability'])
                with (checkout/crosswalk['current_intent']['path']).open('a') as document:document.write('\nchanged\n')
            for label,key in [('prd','prd-business-signoff'),('intent','intent-approval'),('plan','execute-request')]:
                if name=='trace-'+label+'-decision-mismatch':
                    next(e for e in decisions['events'] if e['decision_key']==key)['subject']='fixture://wrong-subject'
                if name=='trace-'+label+'-bytes-mismatch':
                    crosswalk,_=read_json(checkout/approval_meta['traceability'])
                    with (checkout/crosswalk[label]['path']).open('a') as document:document.write('\nchanged\n')
            if name=='approval-source-incomplete':decisions['fetch_status']='partial'
            if name=='approval-stale':decisions['fetched_at']='2000-01-01T00:00:00Z'
            if name=='approval-identity-unknown':decisions['events'][0]['actor']='fixture-unknown'
            if name=='approval-identity-inactive':authority['identities'][0]['state']='inactive'
            if name=='approval-role-wrong':decisions['events'][0]['role']='engineer'
            if name=='approval-mandate-missing':authority['mandates'].pop(0)
            if name=='approval-mandate-revoked':authority['mandates'][0]['state']='revoked'
            if name=='approval-mandate-expired':authority['mandates'][0]['valid_until']='2000-01-01T00:00:00Z'
            if name=='approval-decision-revoked':decisions['events'][0]['state']='revoked'
            if name=='approval-decision-expired':decisions['events'][0]['expires_at']='2000-01-01T00:00:00Z'
            if name=='approval-decision-target-mismatch':decisions['events'][0]['target']['scope']='other'
            if name=='approval-decision-candidate-mismatch':decisions['events'][0]['candidate_fingerprint']='0'*64
            if name=='approval-events-ambiguous':decisions['events'].append(deepcopy(decisions['events'][0]))
            decision_path.write_text(json.dumps(decisions,indent=2)+'\n');authority_path.write_text(json.dumps(authority,indent=2)+'\n')
            if name in ('provenance-source-mismatch','provenance-build-mismatch','provenance-capture-mismatch',
                        'provenance-target-mismatch','provenance-expired','no-go-unproven-provenance'):
                packet, _ = read_json(packet_path)
                if name=='provenance-source-mismatch':packet['source']['commit']='b'*40
                if name=='provenance-build-mismatch':packet['build']['artifact_sha256']='0'*64
                if name in ('provenance-capture-mismatch','no-go-unproven-provenance'):packet['capture']['candidate_fingerprint']='0'*64
                if name=='provenance-target-mismatch':packet['target_observation']['target']['scope']='other'
                if name=='provenance-expired':packet['build']['expires_at']='2000-01-01T00:00:00Z'
                packet_path.write_text(json.dumps(packet,indent=2)+'\n')
            variables = {"CI_JOB_ID": job_id, "CI_COMMIT_SHA": commit,
                         "SCAFFOLD_EVAL_PROJECT": paths[0], "SCAFFOLD_CONSISTENCY_MANIFEST": paths[1],
                         "SCAFFOLD_APPLICABILITY_INVENTORY": paths[2], "SCAFFOLD_CANDIDATE_BINDING": paths[3],
                         "SCAFFOLD_CATALOG_SHA256": ('0' * 64 if name == 'catalog-hash-mismatch' else catalog_hash),
                         "SCAFFOLD_PROVENANCE_PACKET": '' if name=='provenance-missing' else packet_path.relative_to(checkout).as_posix(),
                         "SCAFFOLD_PROVENANCE_POLICY_SHA256": '0'*64 if name=='provenance-policy-mismatch' else prov_meta['policy_sha256'],
                         "SCAFFOLD_APPROVAL_SOURCE": '' if name in ('approval-source-missing','no-go-approval-missing') else decision_path.relative_to(checkout).as_posix(),
                         "SCAFFOLD_AUTHORITY_SOURCE": '' if name=='approval-authority-missing' else authority_path.relative_to(checkout).as_posix(),
                         "SCAFFOLD_APPROVAL_POLICY_SHA256": '0'*64 if name=='approval-policy-mismatch' else approval_meta['policy_sha256'],
                         "SCAFFOLD_TRACEABILITY": '' if name in ('trace-missing','no-go-trace-missing') else approval_meta['traceability'],
                         "SCAFFOLD_PIN_REGISTRY": '' if name == 'pin-mode-off' else pin_path.relative_to(checkout).as_posix(),
                         "SCAFFOLD_PIN_REGISTRY_SHA256": pin_meta['registry_sha256'],
                         "SCAFFOLD_REQUIRE_PIN_REGISTRY": '0' if name == 'pin-mode-off' else '1',
                         "SCAFFOLD_TRACEABILITY_SHA256": '0'*64 if name=='trace-crosswalk-hash-mismatch' else approval_meta['traceability_sha256'],
                         "SCAFFOLD_PROFILE_ASSESSMENT": '' if name == 'missing-assessment' else
                             assessment_variants.get(name, gen_assessment if name == 'gen-topics-omitted' else assessment).relative_to(checkout).as_posix()}
            # Preserve tool lookup for the local shell and avoid passing CI credentials into the fixture.
            env = {"PATH": os.environ.get("PATH", os.defpath), **variables}
            run = subprocess.run(["sh", "-c", script], cwd=checkout, env=env, capture_output=True, text=True)
            (output / f"{name}.log").write_text(run.stdout + run.stderr, encoding="utf-8")
            require(run.returncode == code, f"{name}: expected exit {code}, got {run.returncode}")
            archive = output / f"{name}-artifacts.zip"
            review, ci, files = archive_artifacts(job, checkout, variables, archive)
            for field, var in (('approval_source_sha256', 'SCAFFOLD_APPROVAL_SOURCE'),
                               ('authority_source_sha256', 'SCAFFOLD_AUTHORITY_SOURCE')):
                expected = sha256((checkout / variables[var]).read_bytes()) if variables[var] else None
                require(ci[field] == expected, f'{name}: {field} does not match observed snapshot')
            require(ci["verdict"] == {0: "Pass", 2: "Hold", 3: "No-Go"}[code], "CI verdict mismatch")
            require(review.get('ci_combined_verdict') == ci['verdict'], 'review and CI verdict mismatch')
            with ZipFile(archive) as check_zip:
                review_text = check_zip.read(f"out/profile-evaluation/{job_id}/REVIEW.md").decode('utf-8')
            require(f"**{ci['verdict']}**" in review_text, 'combined review headline missing')
            if ci['verdict'] != 'Pass':
                require('Go untuk' not in review_text and review['go_no_go']['recommendation'] == ci['verdict'],
                        'partial profile recommendation conflicts with combined decision')
            require(review["g4_review"]["verdict"] == g4, f"{name}: G4 verdict differs")
            require(review["go_no_go"]["recommendation"] == recommendation, f"{name}: recommendation differs")
            expected_suites = {'action-deterministic-pass':['action'], 'action-agentic-pass':['agentic'],
                'action-mixed-pass':['action','agentic'], 'action-behavior-mismatch':['action'],
                'action-no-go':['action'],'action-na-mixed-pass':['action','agentic']}.get(name,
                ['action'] if name.startswith('action-na-') else ['harness','inference','rag'])
            require([item["suite"] for item in review["suites"]] == expected_suites,
                    "unexpected suite selection")
            require(review["go_no_go"]["actual_release_approval"] == "Not run", "unexpected release approval")
            if name == "pass":
                require(review["go_no_go"]["gate_records"]["verdict"] == "Hold", "promotion should require approvals")
            if name in ("no-go", "no-go-and-na-pending", "no-go-and-missing-inventory", "no-go-unbound", "no-go-unproven-provenance", "no-go-approval-missing", "no-go-trace-missing"):
                require(review["g4_review"]["failed_suites"] == ["inference"], "failure must be on bound inference")
            results[name] = {
                "job_id": job_id, "exit": run.returncode, "ci_verdict": ci["verdict"], "g4": g4, "recommendation": recommendation,
                "required_suites": {row["suite"]: row["status"] for row in review["suites"]},
                "target_revision": review["target"]["revision"], "run_id": review["run_id"],
                "artifact": archive.name, "artifact_sha256": sha256(archive.read_bytes()), "artifact_paths": files,
            }
        unset = subprocess.run(["sh", "-c", script], cwd=checkout,
                               env={"PATH": os.environ.get("PATH", os.defpath), "CI_JOB_ID": "90999"},
                               capture_output=True, text=True)
        require(unset.returncode == 2, "missing project must hold")
        require(json.loads((checkout / "out/profile-evaluation/90999/ci-review.json").read_text())["verdict"] == "Hold", "missing project must produce Hold artifact")
    write_json(output / "job-verification.json", {
        "mode": "local-shell-and-yaml", "gitlab_runner_execution": "Not run", "gitlab_artifact_upload": "Not run",
        "job": JOB, "yaml_sha256": sha256(CONFIG.read_bytes()), "artifact_when": job["artifacts"]["when"],
        "missing_project_rejected": True, "scenarios": results,
    })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    results = verify(args.output)
    for name, result in results.items():
        print(f"{name} · exit {result['exit']} · CI {result['ci_verdict']} · profil G4 {result['g4']} · {result['artifact']}")


if __name__ == "__main__":
    main()

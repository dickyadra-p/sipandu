"""Run the project's selected evaluation suites and prepare a local G4/G5 review."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from eval_core import fields, fingerprint, ids, read_json, require, text

HERE = Path(__file__).resolve().parent
DEFAULT_PROJECT = HERE / "demo/onboarding/project.json"
sys.path.insert(0, str(HERE.parent))

from gate_check import POLICIES, assess, instant

SUITES = ("rag", "inference", "action", "agentic", "harness", "ml_dl")
PROFILES = ("PROF-DATA", "PROF-GEN", "PROF-RAG", "PROF-ACTION", "PROF-SENSITIVE", "PROF-EXPOSURE")
PROFILE_REQUIRED = {"PROF-RAG": "rag"}
SUITE_STATUS = {0: "Pass", 1: "Fail", 2: "Blocked"}
RECOMMENDATION_EXIT = {"Go untuk pilot terbatas": 0, "Go untuk rollout": 0, "Hold": 2, "No-Go": 3}


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def write_json(path, value):
    with path.open("x", encoding="utf-8") as output:
        json.dump(value, output, indent=2, ensure_ascii=False, allow_nan=False)
        output.write("\n")


def scoped_target(release):
    return {key: release[key] for key in ("project", "environment", "scope")} | {"revision": "sha256:" + sha256(canonical(release))}


def load_plan(project_file):
    project, project_hash = read_json(project_file)
    fields(project, ("schema_version", "target", "target_revision", "inputs"), ("gate_evidence",))
    require(type(project["schema_version"]) is int and project["schema_version"] == 1, "unsupported project schema")
    directory = project_file.resolve().parent
    release, release_hash = read_json(directory / text(project["target"]))
    fields(release, ("schema_version", "mode", "project", "environment", "scope", "release_kind",
                     "active_profiles", "required_suites"))
    require(type(release["schema_version"]) is int and release["schema_version"] == 1, "unsupported target schema")
    require(release["mode"] in ("synthetic", "offline-replay"), "only synthetic or offline-replay targets are accepted")
    require(release["release_kind"] in ("pilot", "rollout"), "release_kind must be pilot or rollout")
    for key in ("project", "environment", "scope"):
        text(release[key])
    profiles = ids(release["active_profiles"])
    require(profiles <= set(PROFILES), "target lists an unknown governance profile")
    required = release["required_suites"]
    require(isinstance(required, dict) and required and required.keys() <= set(SUITES),
            "target must select one or more supported suites")
    for profile, suite in PROFILE_REQUIRED.items():
        require(profile not in profiles or suite in required, f"{profile} requires the {suite} suite")
    require("PROF-ACTION" not in profiles or bool({"action", "agentic"} & set(required)),
            "PROF-ACTION requires an action or agentic suite")
    for setting in required.values():
        fields(setting, ("fingerprint", "suite_sha256", "reason"))
        fingerprint(setting["fingerprint"])
        fingerprint(setting["suite_sha256"])
        text(setting["reason"])
    inputs = project["inputs"]
    require(isinstance(inputs, dict) and inputs.keys() <= required.keys(),
            "input supplied for a suite absent from the locked release target")
    for entry in inputs.values():
        fields(entry, ("suite", "captures", "captures_sha256"))
        text(entry["suite"])
        text(entry["captures"])
        fingerprint(entry["captures_sha256"])
    if "gate_evidence" in project:
        text(project["gate_evidence"])
    target = scoped_target(release)
    require(text(project["target_revision"]) == target["revision"], "project plan and release target revision differ")
    return directory, project, release, target, {"project": project_hash, "target": release_hash}


def locked_copy(path, output, digest):
    data = path.read_bytes()
    require(sha256(data) == digest, f"hash mismatch for {path.name}")
    with output.open("xb") as handle:
        handle.write(data)


def run_suite(name, locked, entry, mode, source, output, applicability_manifest=None, reviewed_at=None):
    row = {
        "suite": name, "reason": locked["reason"], "fingerprint": locked["fingerprint"],
        "suite_sha256": locked["suite_sha256"],
    }
    try:
        require(entry is not None, "selected suite has no input mapping")
        inputs = output / "inputs"
        suite = inputs / f"{name}-suite.json"
        captures = inputs / f"{name}-captures.json"
        locked_copy(source / entry["suite"], suite, locked["suite_sha256"])
        locked_copy(source / entry["captures"], captures, entry["captures_sha256"])
        observed, _ = read_json(captures)
        require(isinstance(observed, dict) and observed.get("mode") == mode, "capture mode differs from the project target")
        runner = HERE / name / "run.py"
        report_path = output / "reports" / f"{name}.json"
        command = [sys.executable, "-B", str(runner), "--suite", str(suite), "--captures", str(captures),
                   "--target-fingerprint", locked["fingerprint"], "--output", str(report_path)]
        if name == 'action':
            command.extend(['--gate-target', str(output / 'gate-target.json')])
            if applicability_manifest:
                command.extend(['--applicability-manifest', str(applicability_manifest)])
            if reviewed_at:
                command.extend(['--review-at', reviewed_at])
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        require(result.returncode in SUITE_STATUS, f"suite process returned exit {result.returncode}")
        report, report_hash = read_json(report_path)
        layout = {
            "suite": locked["suite_sha256"], "captures": entry["captures_sha256"],
            "runner": sha256(runner.read_bytes()), "core": sha256((HERE / "eval_core.py").read_bytes()),
        }
        require(isinstance(report, dict) and report.get("input_sha256") == layout,
                "suite report does not bind to the pinned inputs and runner")
        if name == "action" and report.get("status") != "Blocked":
            require(report.get("action_core_sha256") == sha256((HERE / "agentic/run.py").read_bytes()),
                    "action suite shared core hash mismatch")
            require(report.get("na_validator_sha256") == sha256((HERE.parent / "consistency_check.py").read_bytes())
                    and report.get("na_gate_sha256") == sha256((HERE.parent / "gate_check.py").read_bytes()),
                    "action applicability validator hash mismatch")
        require(report.get("status") == SUITE_STATUS[result.returncode], "suite report and exit status disagree")
        status = report["status"]
        if status in ("Pass", "Fail"):
            require(report.get("mode") == mode and report.get("target_fingerprint") == locked["fingerprint"],
                    "suite verdict does not bind to the required component and mode")
        row.update(status=status, report=f"reports/{name}.json", report_sha256=report_hash,
                   run_id=text(report.get("run_id")), captures_sha256=entry["captures_sha256"],
                   controls=report.get("controls", {}), checks=len(report.get("checks", [])))
        if report.get("error"):
            row["issue"] = report["error"]
        elif status != "Pass":
            row["affected_controls"] = [key for key, check in row["controls"].items()
                                        if check["status"] in ("Fail", "Blocked")]
    except (OSError, ValueError, RecursionError) as error:
        row.update(status="Blocked", issue=str(error))
    return row


def evaluate_gate(action, mode, target, bundle, now, packet_error):
    if mode != "synthetic":
        return {"action": action, "verdict": "Hold", "failed_checks": [],
                "blockers": {"offline-replay": "separate source review is required for real gate evidence"}}
    if packet_error:
        return {"action": action, "verdict": "Hold", "failed_checks": [], "blockers": {"gate-packet": packet_error}}
    try:
        return assess(action, "synthetic", target, bundle, now)
    except ValueError as error:
        return {"action": action, "verdict": "Hold", "failed_checks": [], "blockers": {"gate-packet": str(error)}}


def combine(release_kind, suites, g4_gate, g5_gate):
    failed = [row["suite"] for row in suites if row["status"] == "Fail"]
    missing = [row["suite"] for row in suites if row["status"] == "Blocked"]
    g4_status = ("No-Go" if failed or g4_gate["verdict"] == "No-Go"
                 else "Hold" if missing or g4_gate["verdict"] != "Ready for review" else "Ready for review")
    decisions = POLICIES["promote"][1]
    missing_decisions = [key for key, reason in g5_gate["blockers"].items()
                         if key in decisions and reason == "missing record"]
    recommendation_blockers = {key: reason for key, reason in g5_gate["blockers"].items()
                               if key not in missing_decisions}
    if failed or g4_status == "No-Go" or g5_gate["verdict"] == "No-Go":
        recommendation = "No-Go"
    elif g4_status != "Ready for review" or recommendation_blockers:
        recommendation = "Hold"
    else:
        recommendation = "Go untuk pilot terbatas" if release_kind == "pilot" else "Go untuk rollout"
    return (
        {"suite_verdict": "Fail" if failed else "Blocked" if missing else "Pass",
         "verdict": g4_status, "failed_suites": failed, "blocked_suites": missing, "gate_records": g4_gate},
        {"recommendation": recommendation, "actual_release_approval": "Not run",
         "applies_to_actual_release": False, "release_kind": release_kind,
         "missing_decisions": missing_decisions, "recommendation_blockers": recommendation_blockers,
         "gate_records": g5_gate},
    )


def run_project(project_path, output, reviewed_at=None, applicability_manifest=None):
    source, project, release, target, hashes = load_plan(project_path)
    require(not reviewed_at or release["mode"] == "synthetic", "--at is allowed for synthetic fixtures only")
    now = instant(reviewed_at) if reviewed_at else datetime.now(timezone.utc)
    (output / "inputs").mkdir()
    (output / "reports").mkdir()
    write_json(output / "release-target.json", release)
    write_json(output / "gate-target.json", target)
    suites = [run_suite(name, locked, project["inputs"].get(name), release["mode"], source, output,
                        applicability_manifest, reviewed_at)
              for name, locked in sorted(release["required_suites"].items())]
    bundle = {"schema_version": 1, "records": []}
    packet_error = None
    if "gate_evidence" in project:
        try:
            bundle, hashes["gate_evidence"] = read_json(source / project["gate_evidence"])
            write_json(output / "input-gate-evidence.json", bundle)
        except (OSError, ValueError, RecursionError) as error:
            packet_error = str(error)
    if packet_error is None and all("report" in row for row in suites):
        replay = {
            "schema_version": 1, "target": "release-target.json", "target_revision": target["revision"],
            "inputs": {
                row["suite"]: {
                    "suite": f"inputs/{row['suite']}-suite.json",
                    "captures": f"inputs/{row['suite']}-captures.json",
                    "captures_sha256": row["captures_sha256"],
                }
                for row in suites
            },
        }
        if "gate_evidence" in hashes:
            replay["gate_evidence"] = "input-gate-evidence.json"
        write_json(output / "replay-project.json", replay)
    g4 = evaluate_gate("evaluate", release["mode"], target, bundle, now, packet_error)
    g5 = evaluate_gate("promote", release["mode"], target, bundle, now, packet_error)
    review, recommendation = combine(release["release_kind"], suites, g4, g5)
    return {
        "schema_version": 1, "run_id": "RUN-LOCAL-EVAL-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ"),
        "mode": release["mode"], "reviewed_at": now.isoformat(), "target": target,
        "active_profiles": release["active_profiles"], "input_sha256": hashes, "suites": suites,
        "g4_review": review, "go_no_go": recommendation,
    }


def render_review(report):
    if "error" in report:
        return "# Review evaluasi offline\n\n**G4 Hold · Rekomendasi Hold**\n\n" + report["error"] + "\n"
    review, recommendation = report["g4_review"], report["go_no_go"]
    lines = [
        "# Review evaluasi offline", "",
        f"**G4 {review['verdict']} · Rekomendasi {recommendation['recommendation']}**", "",
        f"Target `{report['target']['revision']}` · Mode `{report['mode']}`",
        f"Run `{report['run_id']}` · Bukti suite **{review['suite_verdict']}**", "",
        "| Suite wajib | Status | Kasus | Bukti |", "| --- | --- | --- | --- |",
    ]
    for row in report["suites"]:
        link = f"[{row['suite']}]({row['report']})" if "report" in row else row.get("issue", "Bukti belum ada")
        checks = row.get("checks", "–")
        lines.append(f"| {row['suite']} | {row['status']} | {checks} | {link.replace('|', '/').replace(chr(10), ' ')} |")
    for name, section in (("G4", review), ("G5", recommendation)):
        records = section["gate_records"]
        lines.extend(["", f"## {name}", "", f"Validator bukti gate mengembalikan **{records['verdict']}**.", ""])
        for key in records["failed_checks"]:
            lines.append(f"- Gagal pada `{key}`.")
        for key, reason in records["blockers"].items():
            lines.append(f"- `{key}` tertahan. {reason}.")
    return "\n".join(lines + ["", "Persetujuan rilis aktual berstatus Not run.", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    parser.add_argument("--output", type=Path, required=True, help="new directory for evidence and review")
    parser.add_argument("--at", help="optional evaluation time for replaying a synthetic gate packet")
    parser.add_argument("--applicability-manifest", type=Path, help="synthetic N/A record for action evaluation")
    args = parser.parse_args()
    try:
        args.output.mkdir()
    except OSError as error:
        print(error, file=sys.stderr)
        return 2
    try:
        report = run_project(args.project, args.output, args.at, args.applicability_manifest)
    except (OSError, ValueError, RecursionError) as error:
        report = {"schema_version": 1, "error": str(error), "g4_review": {"verdict": "Hold"},
                  "go_no_go": {"recommendation": "Hold", "actual_release_approval": "Not run",
                               "applies_to_actual_release": False}}
    write_json(args.output / "review.json", report)
    (args.output / "REVIEW.md").write_text(render_review(report), encoding="utf-8")
    print(f"G4 {report['g4_review']['verdict']} · {report['go_no_go']['recommendation']} · {args.output}")
    return RECOMMENDATION_EXIT[report["go_no_go"]["recommendation"]]


if __name__ == "__main__":
    sys.exit(main())

"""Run the onboarding dry run against a fresh scratch directory."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

sys.dont_write_bytecode = True
tools_dir = Path(__file__).resolve().parent
package = tools_dir.parent
fixture = tools_dir / "onboarding"
sys.path.insert(0, str(fixture))

from cd import digest, run_query
from preflight import evaluate
from review_examples import profile_review, value_review
from test_gate_check import bundle, find, NOW

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, help="New directory for the run. Defaults to a temporary directory.")
parser.add_argument("--go", default="go", help="Go 1.26.10 executable (default: PATH)")
parser.add_argument("--context-template", type=Path, required=True,
                    help="External ZIP for the pinned Context Circuit fixture")
parser.add_argument("--context-bin-dir", default=os.environ.get("CONTEXT_CIRCUIT_BIN_DIR"),
                    help="Local installer's bin directory containing .context-circuit-versions")
args = parser.parse_args()
if not __debug__:
    parser.error("Run without -O so fixture assertions are active")
if sys.version_info < (3, 9):
    parser.error("Python 3.9+ is required")
try:
    context_template = args.context_template.expanduser().read_bytes()
except OSError as exc:
    parser.error(f"Cannot read Context Circuit fixture: {exc}")
template_sha256 = sha256(context_template).hexdigest()
if template_sha256 != (fixture / "context-template.sha256").read_text().strip():
    parser.error("Context Circuit fixture SHA-256 does not match the pinned archive")
go = shutil.which(args.go)
if not go:
    parser.error("Go 1.26.10 is required. Put it on PATH or use --go.")
if not shutil.which("git"):
    parser.error("Git is required")
# Only fixture subprocesses receive this environment. User and system Git configs are disabled.
env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT", "SDKROOT", "DEVELOPER_DIR")
       if name in os.environ}
env.update(PATH=os.pathsep.join((str(Path(go).absolute().parent), env.get("PATH", os.defpath))),
           GOENV="off", GOTOOLCHAIN="local", GOWORK="off", GOPROXY="off", GOSUMDB="off",
           GOTELEMETRY="off", GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1",
           GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0", PYTHONDONTWRITEBYTECODE="1")
if args.context_bin_dir:
    env["CONTEXT_CIRCUIT_BIN_DIR"] = str(Path(args.context_bin_dir).expanduser().resolve())
# The official launcher uses the default installation directory when no override is set.
env["HOME"] = str(Path.home())
if not subprocess.check_output([go, "version"], env=env, text=True).startswith("go version go1.26.10 "):
    parser.error("The pinned dry-run toolchain is Go 1.26.10")
run_dir = args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix="scaffold-dry-run-"))
if args.output:
    run_dir.mkdir(exist_ok=False)
print(f"Evidence directory: {run_dir / 'evidence'}", flush=True)
evidence = run_dir / "evidence"
evidence.mkdir()
app = run_dir / "onboarding-fixture"
app.mkdir()
circuit = run_dir / "context-circuit"
circuit.mkdir()
stage = run_dir / "local-staging"
stage.mkdir()
env.update(GOCACHE=str(run_dir / "go-cache"), GOMODCACHE=str(run_dir / "go-mod-cache"),
           GOPATH=str(run_dir / "go-path"))
events = []


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def save(name, data):
    body = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    (evidence / name).write_text(body.replace(str(run_dir), "$DRY_RUN"))


def event(name, **details):
    events.append({"time_utc": utc_now(), "event": name, **details})


def command(args, cwd, *, log=None, expected=0, extra=None):
    attempt = subprocess.run(args, cwd=cwd, env=env | (extra or {}), text=True, capture_output=True)
    if log:
        save(log, {"exit": attempt.returncode, "stdout": attempt.stdout, "stderr": attempt.stderr})
    if attempt.returncode != expected:
        raise RuntimeError(f"exit {attempt.returncode} for {args}: {attempt.stderr}\n{attempt.stdout[-1400:]}")
    return attempt.stdout


def git(cwd, *args):
    return command(["git", "-c", "core.hooksPath=/dev/null", *args], cwd).strip()


def init_git(cwd):
    git(cwd, "init", "-q", "-b", "main")
    git(cwd, "config", "user.name", "Synthetic dry-run fixture")
    git(cwd, "config", "user.email", "dry-run@example.invalid")


def cc(log, *args):
    return json.loads(command(["sh", ".context-circuit/cli", "--json", *args], circuit, log=log))


def write_record(record, body):
    path = circuit / record["path"]
    frontmatter = path.read_text().split("---", 2)[1]
    path.write_text(f"---{frontmatter}---\n\n{body.strip()}\n")
    return path


def guarded(label, action, target, expected=0, *, from_target=None, omit=None, fail=None, mode="synthetic"):
    proof = bundle(action, target=from_target or target)
    if omit:
        proof["records"].remove(find(proof, omit))
    if fail:
        find(proof, fail)["status"] = "Fail"
    target_file = run_dir / "gate-target.json"
    proof_file = run_dir / "gate-evidence.json"
    target_file.write_text(json.dumps(target))
    proof_file.write_text(json.dumps(proof))
    args = [sys.executable, str(package / "tools/gate_check.py"), "--mode", mode,
            "--action", action, "--target", str(target_file), "--evidence", str(proof_file)]
    if mode == "synthetic":
        args.extend(("--at", NOW.isoformat()))
    result = json.loads(command(args, run_dir, expected=expected))
    save(f"policy-{label}.json", {"input": proof, "result": result, "exit": expected})
    event("v0.6 policy checked", scenario=label, action=action, verdict=result["verdict"])
    return result


def target(revision):
    return {"project": "fixture-onboarding", "environment": "local-dry-run",
            "scope": "synthetic-review", "revision": revision}


event("dry run started", scope="local only", external_writes=False)
command([sys.executable, "-m", "unittest", "discover", "-s", str(package / "tools")],
        run_dir, log="validator-tests.json")
prd_path = package / "docs/examples/ONBOARDING_PRD.md"
template_path = package / "docs/PRD.md"
g1 = evaluate(prd_path.read_text(), template_path.read_text())
g1.update(prd_sha256=digest(prd_path), preflight_template_sha256=digest(template_path),
          validator_sha256=digest(package / "tools/gate_check.py"))
save("G1-preflight.json", g1)
event("G1 fixture permit", decision=g1["g1_fixture_decision"], live_preflight="Not run")
registry_target = target("fixture-registry:New-Product/prd:v0.4")
guarded("G1-ready", "publish-prd", registry_target)
guarded("G1-missing-field", "publish-prd", registry_target, 2, omit="doc-owner")
guarded("G1-invalid-capability", "publish-prd", registry_target, 3, fail="business-capability")
guarded("G1-fixture-to-live", "publish-prd", registry_target, 2, mode="live")

for name in ("gitlab-ci.fixture.json", "cd.py", "ci.sh", "corpus.json", "go.mod", "main.go", "main_test.go", "release-mode.txt"):
    shutil.copy2(fixture / name, app / name)
# The repository has a committed starter before the simulated implementation.
init_git(app)
git(app, "add", "go.mod")
git(app, "commit", "-qm", "Seed local fixture Go module")

template_revision = (fixture / "context-template.revision").read_text().strip()
with ZipFile(BytesIO(context_template)) as archive:
    archive.extractall(circuit)
init_git(circuit)
template_version = command(["sh", ".context-circuit/cli", "version"], circuit).strip()
assert template_version == "2.6.0-sicepat.1"
cc("G2-workspace-init.json", "init", "--name", "Onboarding dry-run fixture",
   "--purpose", "Local simulation only", "--member", "dry-run", "--member-name", "Synthetic reviewer",
   "--member-band", "1")
cc("G2-workspace-connect.json", "workspace", "connect", "--base", "main", "--url", circuit.as_uri())
cc("G2-repo-connect.json", "repo", "connect", "--id", "onboarding", "--path", str(app),
   "--base", "main", "--url", app.as_uri())
intent = cc("G2-intent-create.json", "record", "create", "--kind", "intent", "--slug", "onboarding-dry-run",
            "--title", "Validasi alur pencarian onboarding secara sintetis")
intent_path = write_record(intent, f"""
# Validasi alur pencarian onboarding secara sintetis

## Goal

Telusuri satu contoh PRD onboarding v0.4 dengan sumber dan fallback hingga kandidat lokal dan rollback.

PRD-SHA256: {g1['prd_sha256']}

## Non-goals

Penulisan ClickUp, GitLab remote, penggunaan LLM eksternal dan staging sungguhan berada di luar latihan.

## Constraints

Data fixture, executable lokal Go dan dua manifest yang dapat diverifikasi. Semua keputusan yang diberi awalan SYN hanya data ujian.

## Success criteria

- AC-001.1: minimal 18/20 rujukan yang cocok.
- AC-002.1 dan AC-003.1: 5/5 fallback dan nol hasil dari sumber di luar allowlist pada fixture.
- AC-004.1: readiness lulus pada B, smoke B gagal secara sengaja, lalu fingerprint A identik dan smoke lulus lagi dalam 600 detik lokal.
- AC-005.1: bukti A menghasilkan Hold bila diajukan untuk B sebelum evaluasi B, dan No-Go untuk B setelah smoke wajib gagal.

## Repository scope

`onboarding`, repo fixture lokal.

## Open questions

Tidak ada untuk skenario fixture.
""")
assert not list((circuit / "plans").glob("p*"))
assert "approved_at:" not in intent_path.read_text()
event("intent draft held before approval", intent=intent["id"], plan_count=0)
approval = cc("G2-fixture-approval.json", "record", "approve", "--id", intent["id"], "--text",
              "SYN-G2-D01: keputusan tiruan untuk fixture dry run, tanpa persetujuan manusia atas proyek atau rilis.")
assert "planning_recommended" in json.dumps(approval)
shutil.copy2(intent_path, evidence / "G2-intent-approved.md")
approved_intent_sha256 = digest(evidence / "G2-intent-approved.md")
assert not list((circuit / "plans").glob("p*"))
event("fixture intent approval produced planning recommendation", intent=intent["id"], plan_count=0)
intent_target = target(f"prd:v0.4/{intent['id']}")
guarded("G2-approval-without-request", "plan", intent_target, 2, omit="planning-request")
event("fixture planning request", intent=intent["id"], decision="SYN-G2-P01")
guarded("G2-planning-ready", "plan", intent_target)
plan = cc("G2-plan-create.json", "record", "create", "--kind", "plan", "--slug", "onboarding-local",
          "--title", "Jalankan suite pencarian dan rollback lokal", "--intent", intent["id"], "--repo", "onboarding")
plan_path = write_record(plan, f"""
# Jalankan suite pencarian dan rollback lokal

## Outcome and repository scope

Latihan repo `onboarding` mengikuti contoh PRD v0.4, REQ-001 s.d. REQ-005 dan AC terkait.

Intent-SHA256: {approved_intent_sha256}

## Approach

Go lokal tanpa dependency eksternal menyajikan jawaban fixture. Fixture B sengaja menghapus satu rujukan untuk smoke. Manifest mengikat commit, executable, corpus dan mode. Promosi dan rollback mengganti pointer aktif lokal.

## Tasks and order

- Validasi aturan PRD dan pisahkan data persetujuan tiruan.
- Jalankan lint/format, unit test race dan build dari commit A dan B.
- Uji A, jalankan B sampai smoke gagal, rollback A, lalu uji ulang dan cek fingerprint.

## Risks and checks

CTRL minimum dengan scope lokal untuk latihan. Retrieval dan pemformatan jawaban memakai fixture deterministik. Uji fallback, allowlist, kecocokan sumber dan penolakan reuse bukti lintas kandidat. Cakupan beban, infrastruktur dan otorisasi nyata memerlukan bukti proyek terpisah.
""")
git(circuit, "add", ".")
git(circuit, "commit", "-qm", "Record synthetic intent and linked plan")
order = cc("G2-plan-order.json", "record", "order", "--intent", intent["id"], "--mode", "waves")
assert order["plan_ids"] == [plan["id"]]
check = cc("G2-workspace-check.json", "check")
assert check["ok"]
shutil.copy2(intent_path, evidence / "G2-intent.md")
shutil.copy2(plan_path, evidence / "G2-plan.md")
g2 = {"cli": template_version, "template_commit": template_revision, "template_sha256": template_sha256,
      "intent": intent["id"], "plan": plan["id"],
      "approved_intent_sha256": approved_intent_sha256, "plan_sha256": digest(plan_path),
      "check": check["ok"], "execute_fixture_decision": "SYN-G2-E01", "plan_order": order["plan_ids"]}
save("G2-summary.json", g2)
plan_target = target(f"prd:v0.4/{intent['id']}/{plan['id']}")
guarded("G2-no-execute-request", "execute", plan_target, 2, omit="execute-request")
event("fixture execute requested", plan=plan["id"], decision=g2["execute_fixture_decision"])
guarded("G2-execute-ready", "execute", plan_target)

jobs = json.loads((app / "gitlab-ci.fixture.json").read_text())
assert jobs["stages"] == ["validate", "package", "deploy", "verify", "rollback"]
assert jobs["package_candidate"]["needs"] == ["verify_mr"]
assert jobs["smoke_fixture"]["needs"] == ["deploy_fixture"]
for job in ("deploy_fixture", "rollback_fixture"):
    assert jobs[job]["when"] == "manual" and jobs[job]["environment"]["name"] == "local-dry-run"
    assert jobs[job]["resource_group"] == "onboarding-dry-run"


def run_job(job, lab, extra=None, *, expected=0):
    script = jobs[job]["script"]
    assert len(script) == 1
    return command(["sh", "-c", script[0]], app, log=f"{lab}-{job}.json", expected=expected, extra=extra)


command(["gofmt", "-w", "main.go", "main_test.go"], app)
source_file = app / "main.go"
implemented = source_file.read_text()
start = implemented.index("func search(")
end = implemented.index("func loadGuides(")
stub = "func search(guides []guide, query string) result { return result{} }\n\n"
source_file.write_text(implemented[:start] + stub + implemented[end:])
try:
    red = command(["go", "test", "-race", "-count=1", "-json", "./..."], app, expected=1,
                  log="G3-TDD-red.json")
    failed = [row for line in red.splitlines()
              if (row := json.loads(line)).get("Action") == "fail" and "/" in row.get("Test", "")]
    assert len(failed) == 4
finally:
    source_file.write_text(implemented)
event("fixture TDD red reproduced", failed_subtests=len(failed))
git(app, "add", ".")
git(app, "commit", "-qm", "A: add deterministic onboarding search")
manifests = {}
for release in ("A", "B"):
    if release == "B":
        (app / "release-mode.txt").write_text("drop-smoke-source\n")
        git(app, "add", "release-mode.txt")
        git(app, "commit", "-qm", "B: inject source omission for the rollback drill")
    commit = git(app, "rev-parse", "HEAD")
    verification = run_job("verify_mr", f"G3-{release}")
    tests = [row for line in verification.splitlines()
             if (row := json.loads(line)).get("Action") == "pass" and "/" in row.get("Test", "")]
    assert len(tests) == 4
    run_job("package_candidate", f"G3-{release}", {"FIXTURE_COMMIT": commit})
    directory = stage / release
    directory.mkdir()
    manifest = {"release": release, "commit": commit, "environment": "local-dry-run"}
    for key, origin in (("artifact", "out/search"), ("corpus", "corpus.json"), ("config", "release-mode.txt")):
        path = directory / Path(origin).name
        shutil.copy2(app / origin, path)
        manifest[key] = {"path": path.relative_to(stage).as_posix(), "sha256": digest(path)}
    manifest["fingerprint"] = sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    (directory / "manifest.json").write_text(json.dumps(manifest))
    save(f"G3-manifest-{release}.json", manifest)
    manifests[release] = manifest
    event("G3 fixture build", release=release, commit=commit, tests_passed=len(tests), fingerprint=manifest["fingerprint"])
assert manifests["A"]["fingerprint"] != manifests["B"]["fingerprint"]
assert manifests["A"]["artifact"]["sha256"] != manifests["B"]["artifact"]["sha256"]
save("G3-review.json", {"mode": "local fixture review", "review_record": "SYN-G3-R01",
                       "checks": ["git diff --check", "gofmt", "go vet", "go test -race", "build from final commit"],
                       "real_gitlab_pipeline": "Not run"})

cd_env = {"FIXTURE_PYTHON": sys.executable, "FIXTURE_CD": str(app / "cd.py"), "FIXTURE_STATE": str(stage),
          "FIXTURE_ENVIRONMENT": "local-dry-run", "FIXTURE_OPERATOR": "operator-fixture"}


def cd_job(job, label, release=None, *, expected=0, extra=None):
    settings = cd_env | ({"FIXTURE_RELEASE": release} if release else {}) | (extra or {})
    result = run_job(job, label, settings, expected=expected)
    return json.loads(result) if result else None


def evaluate_active(label):
    active = json.loads((stage / "active.json").read_text())
    groups = [
        ("Setup Go", "setup-go", ["setup go", "versi go", "persiapan laptop", "toolchain lokal"]),
        ("Akses repositori", "repo-access", ["akses repo", "akses gitlab", "repo pertama", "akun git"]),
        ("Merge request", "merge-request", ["buat mr", "review kode", "format mr", "reviewer"]),
        ("Pemeriksaan lokal", "local-checks", ["jalanin test", "unit test", "cek linter", "uji lokal"]),
        ("Bantuan onboarding", "help", ["minta bantuan", "channel engineering", "buddy onboarding", "jam onboarding"]),
    ]
    cases = [(query, {"title": title, "source": f"fixture://onboarding/{source}"}, "TEST-001")
             for title, source, queries in groups for query in queries]
    fallback = {"fallback": "fixture://onboarding/index"}
    cases.extend((query, fallback, "TEST-002")
                 for query in ("pajak", "menu kantin", "pengiriman", "kata sandi", ""))
    cases.append(("arsip privat", fallback, "TEST-003"))
    results = []
    totals = {}
    for query, expected, test in cases:
        observed = run_query(stage, active, "-query", query)
        passed = observed == expected
        results.append({"test": test, "fixture_query": query, "pass": passed, "observed": observed})
        totals[test] = totals.get(test, 0) + int(passed)
    assert totals["TEST-001"] >= 18 and totals["TEST-002"] == 5 and totals["TEST-003"] == 1
    save(f"G4-{label}-acceptance.json", {"fingerprint": active["fingerprint"], "totals": totals, "results": results})
    return totals


cd_job("deploy_fixture", "G4-A-unauthorized-fixture", "A", expected=1, extra={"FIXTURE_OPERATOR": ""})
assert not (stage / "active.json").exists()
target_a = target(manifests["A"]["fingerprint"])
target_b = target(manifests["B"]["fingerprint"])
guarded("G3-without-operator", "stage", target_a, 2, omit="staging-authorization")
guarded("G3-A-stage-ready", "stage", target_a)
first_deploy = cd_job("deploy_fixture", "G4-A-start", "A")
first_smoke = cd_job("smoke_fixture", "G4-A-start")
first_acceptance = evaluate_active("A-start")
event("A ready and smoke passed", **first_deploy)

blocked = guarded("G5-mismatched-fingerprint", "promote", target_b, 2,
                  from_target=target_a)["verdict"]
assert blocked == "Hold"
event("promotion withheld on mismatched evidence", requested="B", evidence="A", verdict=blocked)
guarded("G3-B-stage-ready", "stage", target_b)
second_deploy = cd_job("deploy_fixture", "G4-B-injected", "B")
event("B active under fixture-only fault drill", **second_deploy)
second_smoke = cd_job("smoke_fixture", "G4-B-injected", expected=42)
detected = time.monotonic()
event("B smoke failed", release="B", observed=second_smoke["observed"])
assert second_smoke["readiness"] == "Pass" and second_smoke["smoke"] == "Fail"
assert second_smoke["observed"] == {"title": "Akses repositori"}
guarded("G4-B-smoke-failed", "evaluate", target_b, 3, fail="functional-smoke")
no_go = guarded("G5-B-blocked-after-smoke", "promote", target_b, 3,
                fail="g4-current", omit="operator-authorization")["verdict"]
assert no_go == "No-Go"
guarded("G4-recovery-ready", "rollback",
        target(f"restore:{manifests['A']['fingerprint']}/from:{manifests['B']['fingerprint']}"))
restored = cd_job("rollback_fixture", "G4-A-restored")
restored_smoke = cd_job("smoke_fixture", "G4-A-restored")
elapsed = time.monotonic() - detected
active = json.loads((stage / "active.json").read_text())
assert restored_smoke["smoke"] == "Pass" and restored == first_deploy and active == manifests["A"]
assert elapsed <= 600
event("A smoke passed after rollback", seconds=elapsed, fingerprint=active["fingerprint"])
restored_acceptance = evaluate_active("A-restored")
assert restored_acceptance == first_acceptance
guarded("G4-A-recovered", "evaluate", target_a)
event("restored A acceptance passed", fingerprint=active["fingerprint"], totals=restored_acceptance)

g4 = {"start_A": first_smoke, "fault_B": second_smoke, "restored_A": restored_smoke,
      "same_A_manifest": active == manifests["A"], "seconds_to_smoke_pass": elapsed,
      "acceptance_A_initial": first_acceptance, "acceptance_A_restored": restored_acceptance,
      "operator_denial": "Pass", "rollout_scope": "local only"}
g5 = {"mismatched_B_evidence": blocked, "failed_B": no_go,
      "restored_A": "Pass for local recovery", "real_release_decision": "Not run"}
profiles = profile_review(restored_acceptance)
value = value_review()
save("G4-profile-exercises.json", profiles)
save("G5-baseline-roi.json", value)
event("G5 fixture verdict", **g5)
save("G4-summary.json", g4)
save("G5-decision.json", g5)
save("timeline.json", events)
save("summary.json", {"g1": g1, "g2": g2, "g3": manifests, "g4": g4, "g5": g5,
                      "profiles": profiles, "baseline_roi": value})
print(json.dumps({"intent": intent["id"], "plan": plan["id"], "acceptance": first_acceptance,
                  "A_B_A": [first_smoke["smoke"], second_smoke["smoke"], restored_smoke["smoke"]],
                  "seconds": round(elapsed, 4), "G5": g5,
                  "profiles_exercised": len(profiles), "roi_cases": len(value["scenarios"])}, ensure_ascii=False))

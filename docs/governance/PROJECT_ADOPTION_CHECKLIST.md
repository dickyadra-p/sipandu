# Checklist adopsi AI Governance di repo proyek

Gunakan checklist ini untuk satu kandidat dan satu scope rilis. Lead dan Business Owner menunjuk pemilik kontrol serta reviewer sejak awal. Rekam keputusan dan bukti di dokumen proyek yang dirujuk tiap langkah. [Workflow dan peran](WORKFLOW.md)

## 1. Tentukan konteks dan profil

- [ ] Baca [instruksi adaptasi proyek](../../PROJECT_ADAPTATION.md) dalam mode REVIEW. Catat use case, outcome, pengguna, data, aksi yang mungkin dilakukan, scope rilis, tier risiko, serta pemilik keputusan di [Project Context](PROJECT_CONTEXT.md). Untuk repo aktif, review penggabungan root README, CONTRIBUTING, dan SECURITY.
- [ ] Pilih semua profil yang terpicu dan terapkan kontrol minimum. Catat alasan, reviewer dan bukti applicability di [Risk Register](RISK_REGISTER.md). Petakan setiap kontrol ke REQ/AC, TEST-ID, tahap dan bukti. Gunakan [kontrol minimum dan profil](CONTROL_PROFILES.md).
- [ ] Agent mengusulkan applicability tiap check kondisional beserta sumber@revisi, scope, keterbatasan dan pemicu peninjauan ulang. Pemilik domain berwenang mengonfirmasi keputusan N/A melalui record manusia yang dapat diverifikasi. N/A tanpa konfirmasi atau bukti memadai tetap TBD/Hold pada gate terkait; kontrol minimum tetap berlaku. [Aturan HITL](CONTROL_PROFILES.md#adopsi-sesuai-profil-dan-konfirmasi-applicability)
- [ ] Bila membantu, jalankan [pembuat usulan check profil](../examples/PROFILE_MAPPING_OFFLINE.md); review daftar dan sumbernya bersama pemilik domain. Proposal tidak otomatis menjadi inventory atau approval.
- [ ] Pakai [katalog prompt](../prompts/INDEX.md) untuk menyesuaikan satu Markdown existing per langkah. Bekukan desain evaluasi sebelum hasil kandidat dipakai untuk mengambil keputusan.

| Perilaku dalam scope | Suite awal | Pemeriksaan proyek yang perlu dipastikan |
| --- | --- | --- |
| Retrieval dari dokumen atau indeks · PROF-RAG | `rag` | Holdout, versi corpus, ACL, sitasi, cache dan fallback sesuai data proyek. |
| Serving model atau embedding | `inference` | Versi model efektif, schema dan toleransi. Tetapkan beban, SLO dan benchmark lokal/staging sesuai kebutuhan. |
| Aksi deterministik / agent menulis atau mengirim aksi · PROF-ACTION | `action` / `agentic` / keduanya | Scope aksi/tool, approval, efek samping, retry dan mekanisme stop; pilih keduanya untuk perilaku campuran. |
| Harness mengelola state, replay, atau grader | `harness` | Isolasi antar-run, trace berurutan, dan penanganan kegagalan grader. |
| Klasifikasi ML/DL dalam scope · cek PROF-DATA | `ml_dl` | Lineage, split anti-leakage, fit aktual dan metrik per kelas. Tambahkan check untuk tipe tugas atau split lain sesuai proyek. |

Rujuk suite yang sesuai di [dry run suite proyek](../examples/PROJECT_EVAL_OFFLINE.md). Sertakan check lain yang dipicu profil, misalnya evaluasi generatif, data/freshness, privasi, keamanan, UAT dan kapasitas. Tandai N/A pada check kondisional dengan alasan dan review pemilik domain.

## 2. Siapkan handoff G1 dan G2

- [ ] PM memeriksa list dan status awal Registry, Business Capability, dan Doc Owner melalui [preflight PRD](../PRD.md#checklist-preflight-registry-prd). Kaitkan Problem Statement, BRD, PRD resmi SOP-PM-001, versi acceptance, dan sign-off yang berlaku. Bekukan baseline atau rencana pengukuran yang disetujui.
- [ ] Presentasikan Intent–Plan native. Catat approval manusia untuk Intent, permintaan planning dan permintaan execute yang merujuk Plan@revisi setelah presentasi. Pakai [pemetaan wewenang dan integrasi](INTEGRATION.md) serta [Approval Log](APPROVALS.md).
- [ ] Lead dan pemilik domain meninjau data yang diizinkan, holdout/fixture, oracle atau rubrik, minimum sampel, ambang per segmen dan kondisi gagal. Catat dependency, reviewer, gap, dan pekerjaan berikutnya di [Evaluation Design](../design/EVALUATION.md) dan [Test Plan](../evaluation/TEST_PLAN.md).

## 3. Siapkan kandidat dan jalur GitLab pada G3

- [ ] Ikat MR, review rekan, checks wajib dan hasil build ke commit kandidat. Simpan digest artefak, konfigurasi, versi model/prompt/corpus/policy yang material, serta target lingkungan dan scope. Rujuk [standar engineering](ENGINEERING_STANDARD.md) dan [Traceability](TRACEABILITY.md).
- [ ] Dari manifest kandidat independen, isi `release-target.json` dengan profil aktif, suite wajib, fingerprint tiap komponen, dan SHA-256 file suite. Isi `project.json` dengan fingerprint gabungan target, path suite, capture yang sudah disanitasi, dan SHA-256 tiap capture. Cocokkan target dari sumber build sebelum replay. [Kontrak input dan cara replay](../examples/PROJECT_EVAL_OFFLINE.md)
- [ ] Jalankan baseline fixture onboarding, lalu dry run scope proyek dengan manifest dan capture yang sesuai. Simpan `review.json`, `REVIEW.md`, `gate-target.json`, `release-target.json`, serta laporan tiap suite. Validasi setiap RUN-ID, TEST-ID, hash, dan fingerprint yang akan ditautkan di [Results](../evaluation/RESULTS.md).
- [ ] Aktifkan job `.scaffold_evaluate_profiles` pada jalur test/review sesuai pipeline proyek. Set `SCAFFOLD_EVAL_PROJECT`, `SCAFFOLD_CONSISTENCY_MANIFEST`, `SCAFFOLD_APPLICABILITY_INVENTORY`, `SCAFFOLD_CANDIDATE_BINDING`, `SCAFFOLD_PROFILE_ASSESSMENT`, `SCAFFOLD_CATALOG_SHA256`, `SCAFFOLD_PROVENANCE_PACKET` dan `SCAFFOLD_PROVENANCE_POLICY_SHA256` pada input fixture yang ditinjau dan diikat ke kandidat; periksa daftar kontrol serta approval pada sumber resmi. CI contoh tetap hanya untuk fixture sintetis dan receipt bukan provenance live. Siapkan artifact input sebelumnya jika diperlukan, dan gunakan runner yang berwenang. Verifikasi Pass, Hold, No-Go serta unduh artifact tiap job dari GitLab. Simpan URL pipeline/job, runner ID, commit, status dan masa retensi. [Template dan petunjuk GitLab](../examples/ci/CI_CD.md)
- [ ] Untuk latihan CI, sediakan pula `SCAFFOLD_APPROVAL_SOURCE`, `SCAFFOLD_AUTHORITY_SOURCE` dan `SCAFFOLD_APPROVAL_POLICY_SHA256`. Snapshot dan policy contoh hanya sintetis; verifikasi kewenangan nyata mengikuti sumber organisasi setelah adapter live disetujui dan diintegrasikan. [Adapter approval sintetis](../examples/ci/APPROVAL_SOURCE_OFFLINE.md)
- [ ] Sediakan crosswalk dan pin `SCAFFOLD_TRACEABILITY` serta `SCAFFOLD_TRACEABILITY_SHA256`; cocokkan PRD, snapshot Intent yang disetujui, Intent terkini dan Plan. Konfirmasi sumber/pin independen dan aturan metadata sebelum adopsi live. [Traceability fixture](../examples/ci/TRACEABILITY_OFFLINE.md)

```sh
python3 tools/evaluation/run_selected.py --output ./review-onboarding
python3 tools/evaluation/run_selected.py --project ci/evaluation/project.json --output ./review-kandidat
```

Pakai nama direktori output baru per run. Mode `offline-replay` menghasilkan bukti teknis untuk review dan menahan rekomendasi Go sampai ada review gate melalui sumber resmi. Job contoh memakai `allow_failure: false`, sehingga exit Hold tetap menghentikan jalur yang mensyaratkan job hijau. Tempatkan replay ini pada jalur review evidence yang sesuai dan tetapkan job release terotorisasi melalui kontrak gate resmi. [Bukti fixture runner resmi](../examples/ci/official-runner/Hasil-Uji-Runner-GitLab-Resmi-Profile-Eval-301867.md)

## 4. Review bukti G4 pada kandidat yang sama

- [ ] Cocokkan target lingkungan, scope dan fingerprint aktual dengan kandidat. Periksa `target-binding` dan `deployed-fingerprint` dari sumber yang berwenang. Catat readiness dan hasil `functional-smoke` terpisah.
- [ ] Gabungkan laporan suite, check tambahan, audit dan UAT dalam `evaluation-audit-uat`. Tautkan denominator, hasil per segmen, regresi, temuan terbuka, reviewer dan retest di [Results](../evaluation/RESULTS.md). Minta review domain sesuai risiko.
- [ ] Tautkan `rollback-rehearsal` dengan known-good baseline, bukti pemulihan state bila berlaku, pengukuran waktu, operator dan hasil smoke ulang. Pertahankan bukti asal dan environment pada setiap record.
- [ ] Verifikasi mode, sumber, reviewer, scope, fingerprint, masa berlaku dan status terkini sebelum menilai packet seperti pada [kontrak bukti gate](GATE_EVIDENCE.md). Kegagalan wajib terverifikasi menghasilkan No-Go. Bukti wajib kurang, usang atau berbeda target menghasilkan Hold. Ready for review membawa bukti ke Lead, QA/reviewer, Business Owner untuk UAT dan pemilik domain yang berlaku. Simpan keputusan G4 di [Approval Log](APPROVALS.md).

```sh
python3 tools/gate_check.py --mode live --action evaluate \
  --target path/to/g4-target.json --evidence path/to/g4-verified-evidence.json
```

Gunakan perintah tersebut setelah pemilik gate memverifikasi provenance serta kewenangan reviewer terhadap sumber resmi. Untuk latihan, gunakan mode sintetis dan packet fixture.

## 5. Review G5 dan catat Go/No-Go

- [ ] Tautkan `g4-current` ke keputusan G4 pada fingerprint yang sama. Untuk promosi lintas environment, simpan record G4 asal dan verifikasi selisih konfigurasi serta binding pada target promosi.
- [ ] Periksa `required-controls`, `target-binding`, `recovery-ready`, dan `value-ready`. Catat monitoring, on-call, stop rule, prosedur rollback, owner, dan window operasi di [Release Plan](../deploy/RELEASE_PLAN.md). Rujuk [Runbook](../deploy/RUNBOOK.md).
- [ ] Bedakan **Hold** saat bukti kurang dan **No-Go** saat kontrol wajib atau ambang bisnis terverifikasi gagal. Untuk **Go pilot terbatas**, catat cohort, durasi, batas biaya, hipotesis dan rencana ukur, serta tanggal review ulang. Untuk **Go rollout**, bandingkan baseline dan outcome/ROI terukur sesuai scope dan horizon yang sama. Rekam pertimbangan di [Go/No-Go](../deploy/GO_NO_GO.md).
- [ ] Catat keputusan eksplisit `business-release`, `technical-release` dan `operator-authorization` dari pemilik yang berwenang. Business Owner menyetujui sisi bisnis, Lead sisi teknis, dan Infra/release owner mengotorisasi operasi sesuai workflow. Untuk kekurangan bukti, catat owner dan syarat retest. Rujuk [Approval Log](APPROVALS.md).

```sh
python3 tools/gate_check.py --mode live --action promote \
  --target path/to/g5-target.json --evidence path/to/g5-verified-evidence.json
```

Validator memeriksa kelengkapan record yang dipasok. Simpan hasil validator, keputusan manusia, dan hasil eksekusi sebagai rekaman yang terpisah.

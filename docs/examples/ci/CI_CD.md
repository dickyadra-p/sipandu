# Referensi CI/CD dan pemulihan

[Contoh YAML GitLab](gitlab-ci.example.yml) menyediakan job tersembunyi yang dapat diperluas oleh repo proyek. Tim proyek menyiapkan adapter, runner, protection rules, dan binding environment sebelum mengaktifkan job. Cocokkan versi dan kemampuan instalasi GitLab saat adopsi. [GitLab manual jobs](https://docs.gitlab.com/ci/jobs/job_control/) · [GitLab resource groups](https://docs.gitlab.com/ci/resource_groups/)

| Jalur | Perilaku yang harus disediakan adapter |
| --- | --- |
| MR · `verify_project` | Jalankan checks dan review sesuai scope MR. Runner MR memakai akses minimum. Simpan hasil dan identitas revision yang ditinjau |
| Evaluasi profil · `.scaffold_evaluate_profiles` | Jalankan runner suite serta pemeriksaan applicability HITL untuk target yang sama. Simpan verdict CI gabungan, laporan status G4 dan bukti per suite |
| Commit final · `build_immutable` | Review dan check ulang pada commit final jika belum dicakup. Build sekali di runner berizin. Simpan commit, digest OCI atau identitas immutable setara, provenance, manifest dan versi config. Promosi menggunakan manifest resmi beserta identitas artefak itu |
| Staging · `release_adapter stage` | Resolusi target dan identitas operator dari sumber tepercaya. Validasi bukti `stage`. Di bawah lock, cocokkan kandidat dan status target terkini, lalu apply melalui satu jalur yang disetujui. Verifikasi digest aktif, readiness dan smoke sebelum menutup job. Simpan hasil G4 dengan fingerprint yang diamati |
| Promosi · `release_adapter promote` | Validasi `promote`, approval target/window, dan pemetaan bukti G4 ke target yang diajukan. Jalankan keputusan pemilik dalam scope yang tercatat. Simpan target dan fingerprint aktual |
| Pemulihan · `release_adapter rollback` | Validasi `rollback` untuk baseline yang dipilih dan insiden atau rehearsal terkait. Job dapat dipicu terpisah dari job kandidat gagal. Di bawah lock yang sama, pastikan state aktif masih sesuai insiden, lalu pulihkan dan verifikasi baseline |

## Job evaluasi profil offline

Aktifkan job tersembunyi `.scaffold_evaluate_profiles` dari `.gitlab-ci.yml` proyek. Runner job membutuhkan Python 3.9+ dan manifest serta capture yang sudah tersedia lokal di checkout atau artifact job sebelumnya.

```yaml
include:
  - local: /docs/examples/ci/gitlab-ci.example.yml

evaluate_profiles:
  extends: .scaffold_evaluate_profiles
  variables:
    SCAFFOLD_EVAL_PROJECT: ci/evaluation/project.json
    SCAFFOLD_CONSISTENCY_MANIFEST: ci/evaluation/consistency.json
    SCAFFOLD_APPLICABILITY_INVENTORY: ci/evaluation/applicability-inventory.json
    SCAFFOLD_CANDIDATE_BINDING: ci/evaluation/binding.json
    SCAFFOLD_PROFILE_ASSESSMENT: ci/evaluation/profile-assessment.json
    SCAFFOLD_PROVENANCE_PACKET: ci/evaluation/provenance.json
    SCAFFOLD_PROVENANCE_POLICY_SHA256: <sha-policy-sintetis>
    SCAFFOLD_APPROVAL_SOURCE: ci/evaluation/decisions.json
    SCAFFOLD_AUTHORITY_SOURCE: ci/evaluation/authority.json
    SCAFFOLD_APPROVAL_POLICY_SHA256: <sha-policy-approval-sintetis>
    SCAFFOLD_TRACEABILITY: ci/evaluation/traceability.json
    SCAFFOLD_TRACEABILITY_SHA256: <sha-crosswalk-dari-input-independen>
    SCAFFOLD_CATALOG_SHA256: <sha-katalog-dari-konfigurasi-terlindungi>
```

Isi path input dan hash katalog yang telah ditinjau; GitLab memasok `CI_COMMIT_SHA` sebagai commit yang diperiksa. Kunci fingerprint kandidat dan pilihan suite sesuai [kontrak evaluasi profil](../PROJECT_EVAL_OFFLINE.md). `SCAFFOLD_CONSISTENCY_MANIFEST` merujuk requirement, test, report dan record `applicability`; masing-masing N/A harus memuat rujukan evidence dan konfirmasi manusia sesuai [aturan HITL](../../governance/CONTROL_PROFILES.md#adopsi-sesuai-profil-dan-konfirmasi-applicability). `SCAFFOLD_APPLICABILITY_INVENTORY` menyatakan daftar check yang harus ada, termasuk `CTRL-01` sampai `CTRL-06`. Cocokkan daftar dengan seluruh kontrol minimum dan profil yang dipicu, lalu simpan dan lindungi sumber inventory sesuai proses proyek. Jika capture dipasok job sebelumnya, definisikan dependensi serta pengambilan artifact sesuai pipeline proyek.

Inventory JSON memakai `schema_version: 1`, `mode`, `target` (project, environment, scope, revision), `active_profiles`, `source_ref`, `catalog_sha256`, dan `required_check_ids`. `target`, mode dan daftar profil harus sama dengan manifest kandidat. Daftar ID harus mencakup semua topik katalog yang dipicu profil dan suite serta tepat sama dengan record applicability; setiap CTRL minimum perlu berstatus `Applicable`, bukan N/A. Lihat [contoh inventory sintetis](applicability-inventory.synthetic.json) dan fixture yang dihasilkan `verify_gitlab_job_local.py` untuk latihan; untuk penggunaan nyata, rujuk rekaman otoritatif proyek. Inventory, hash katalog, binding atau commit yang tidak ada atau tidak cocok menghasilkan Hold. [Latihan binding](../CANDIDATE_BINDING_OFFLINE.md).

Assessment CI sintetis memuat `schema_version`, `mode`, target yang sama, `profiles` untuk keenam profil (state, reason, source_refs) dan `action_behavior` (kind, reason, source_refs). Gunakan `assessment.json` yang dihasilkan fixture sebagai contoh; file proposal profile mapper berdiri sendiri belum memenuhi kontrak ini. State unknown, profil hilang, konflik dengan target, target berbeda atau pilihan suite yang tidak cocok menghasilkan Hold. Assessment memakai referensi `fixture://` dan tidak membuktikan kebenaran sumber atau approval manusia. [Detail dan uji](HASIL_PROFILE_ASSESSMENT_LOKAL.md).

CI sintetis juga memerlukan receipt `SCAFFOLD_PROVENANCE_PACKET` dan hash policy sintetis independen; salah satu hilang atau tidak cocok → Hold. Hash policy di contoh hanya latihan pin, bukan bukti bahwa konfigurasi GitLab sesungguhnya terlindungi. [Kontrak provenance dan batas](PROVENANCE_OFFLINE.md).

Snapshot keputusan dan otoritas juga wajib pada job fixture. Adapter memeriksa sumber, identitas, mandat, rentang waktu, pencabutan, revisi dan target terhadap policy sintetis; snapshot yang tidak lengkap atau tidak cocok → Hold. Klaim fixture tidak membuktikan approval manusia pada sumber resmi. [Kontrak dan uji](APPROVAL_SOURCE_OFFLINE.md).

Crosswalk PRD → approved Intent → Plan dan hash-nya disediakan terpisah dari snapshot keputusan. CI memeriksa byte PRD, snapshot Intent yang disetujui, Intent saat ini, Plan, ID serta hubungan hash. Traceability yang hilang atau berbeda menahan adapter approval. Hash input latihan bukan jaminan sumbernya independen atau terlindungi. [Latihan traceability](TRACEABILITY_OFFLINE.md).

CI memanggil `ci_review.py` untuk assessment, applicability, binding, provenance dan sumber approval sintetis. **`ci-review.json`, verdict pada awal `REVIEW.md`, dan rekomendasi di `review.json` adalah hasil gabungan CI**. Ketidakcocokan provenance menahan atribusi kegagalan ke kandidat: Hold. No-Go pada kandidat dengan binding dan rantai sintetis lengkap didahulukan atas Hold lainnya, termasuk approval yang belum tersedia. Laporan dan hash masing-masing pemeriksaan dicatat di artifact.

| Exit job | Arti |
| --- | --- |
| 0 · Pass CI | Assessment, applicability, binding, provenance, sumber approval sintetis dan suite lulus pada fixture lengkap. Persetujuan rilis tetap melalui alur pemilik keputusan. |
| 2 · Hold | Bukti wajib belum lengkap, tidak cocok, atau target belum dapat divalidasi. |
| 3 · No-Go | Bukti yang cocok dengan target menunjukkan kontrol atau nilai yang diwajibkan gagal. |

Hold dan No-Go menghasilkan status job gagal dengan `allow_failure: false`. `artifacts: when: always` menyimpan `ci-review.json`, `applicability-review.json`, `binding-review.json`, `profile-assessment-review.json`, `provenance-review.json`, `approval-source-review.json`, `traceability-review.json`, `REVIEW.md`, `review.json`, target gabungan, dan `reports/` pada `out/profile-evaluation/$CI_JOB_ID/` saat file tersedia. Contoh menyimpan artifact 14 hari. Sanitisasi isi report sesuai kebijakan proyek. Salinan capture mentah, file input gate, snapshot sumber dan manifest replay berada di luar daftar upload.

Untuk mengulang uji lokal atas script yang persis dibaca dari YAML, siapkan Python dan Ruby dengan Psych. Verifier mengeksekusi shell job pada checkout sementara dan membuat arsip lokal dari daftar path artifact.

```sh
python3 tools/evaluation/verify_gitlab_job_local.py --output ./bukti-job-lokal
```

Arsip lokal memuat Pass/Hold/No-Go, approval pending, inventory/check hilang, prioritas No-Go, dan hash file. Pada fixture onboarding, job evaluasi diverifikasi di runner instance GitLab dan ketiga artifact berhasil diunggah. Lihat [hasil runner resmi dan arsip](official-runner/Hasil-Uji-Runner-GitLab-Resmi-Profile-Eval-301867.md) serta [checklist adopsi](../../governance/PROJECT_ADOPTION_CHECKLIST.md).

Job meneruskan exit verdict gabungan. Dalam mode `offline-replay`, job tetap Hold karena provenance dan otoritas live harus diverifikasi di sumber resmi. Tempatkan job replay pada jalur review yang sesuai ketika bukti live masih tertahan.

### Binding dan serialisasi operasi

- Kaitkan identitas akun atau cluster, namespace, workload, environment, operator dan window pada target yang disetujui. Baca ulang target efektif sebelum mutasi. Sumber binding dan approval ada pada konfigurasi yang diproteksi atau sistem resmi. Nilai bebas dari pengguna job hanya dapat dipakai sebagai permintaan yang diverifikasi.
- Gunakan satu lock per target efektif untuk deploy dan rollback. Tahan lock hingga pemeriksaan sesudah mutasi selesai. GitLab `resource_group` dipakai untuk job dalam proyek yang sama. Bila pipeline, operator lain atau GitOps juga bisa mengubah workload, gunakan satu jalur mutasi atau penguncian bersama. Baca ulang revisi aktif saat job keluar dari antrean dan hentikan job usang.
- Pisahkan identitas MR, build, staging dan produksi. Gunakan environment yang diproteksi dan persetujuan resmi sebelum mutasi. Periksa konfigurasi job hasil perluasan, termasuk pemilihan runner, `needs`, scope akses, dan job manual yang memblokir jalur biasa. Untuk pemulihan, sediakan jalur operator yang tetap tersedia setelah job promosi gagal.

### Rollback A → B → A

1. **Baseline A.** Simpan fingerprint aktual dan referensi immutable untuk artefak, manifest, konfigurasi dan perubahan state. Konfirmasi kesiapan recovery serta target waktu pulih dengan Infra.
2. **Kandidat B.** Rekam fingerprint B yang aktif dan hasil readiness. Jalankan smoke fungsional dari perspektif pengguna. Catat waktu deteksi dan kegagalan. Tahan promosi dan jalankan pemulihan sesuai runbook.
3. **Pulihkan A.** Pilih baseline yang terotorisasi. Sinkronkan manifest dan konfigurasi yang sesuai. Jika state atau schema berubah, gunakan strategi kompatibilitas, restore terverifikasi, atau forward-fix yang disetujui sesuai dampaknya.
4. **Verifikasi pemulihan.** Cocokkan fingerprint aktual dengan baseline. Ulangi readiness, smoke fungsional, dan pemeriksaan integritas state yang berlaku. Simpan waktu pulih, operator, referensi job dan keputusan lanjut. Jika pemulihan gagal, pertahankan status insiden dan jalankan eskalasi/fallback dari runbook.

Pada Kubernetes, rollback revisi Deployment mencakup pod template. Pulihkan versi konfigurasi eksternal, data dan komponen terkait sesuai strategi proyek. [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-back-a-deployment)

Rujuk [format bukti gate](../../governance/GATE_EVIDENCE.md), [Release Plan](../../deploy/RELEASE_PLAN.md), dan [Runbook](../../deploy/RUNBOOK.md). Jalur di sini memerlukan review serta validasi pada lingkungan proyek sebelum digunakan.


Validator menegakkan topik seed katalog yang dipicu serta kesesuaian inventory; ia tidak menemukan semua kontrol yang seharusnya ada di luar katalog. Nilai `human`, source_ref, dan status `Approved` dalam file tidak membuktikan identitas, kewenangan atau keadaan terkini. Reviewer perlu membandingkan inventory dengan kontrol/pemicu yang berlaku dan memverifikasi bukti serta approval di sumber resmi. Jangan mengisi evidence live melalui fixture atau menyimpulkan izin rilis dari job hijau.

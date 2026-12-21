# Dry run offline untuk suite proyek

Runner menjalankan suite yang dikunci dalam target proyek. Hasilnya digabung menjadi laporan review G4 dan rekomendasi Go/No-Go lokal, dengan bukti per suite. Python 3.9+ cukup untuk replay capture yang sudah ada.

## Jalankan satu perintah

Dari root scaffold yang diekstrak, jalankan contoh onboarding sintetis.

```sh
python3 tools/evaluation/run_selected.py --output ./review-onboarding
```

Contoh read-only memilih RAG untuk retrieval, inference untuk kontrak embedding, dan harness untuk workflow replay. Ketiga suite mengevaluasi capture lokal pada scope contoh. Seluruh suite yang terpilih lulus. Review G4 dan rekomendasi tetap Hold sampai bukti di luar suite tersedia. Exit 2 pada demo ini adalah hasil evaluasi kelengkapan bukti.

Untuk proyek, siapkan manifest seperti [project.json](../../tools/evaluation/demo/onboarding/project.json) dan [release-target.json](../../tools/evaluation/demo/onboarding/release-target.json). Setelah capture dari adapter tersedia, jalankan semua suite yang dipilih dengan:

```sh
python3 tools/evaluation/run_selected.py --project path/to/project.json --output ./review-kandidat
```

Gunakan direktori output baru. Runner memanggil entrypoint suite yang dibundel dengan file JSON lokal. Capture bisa dibuat atau diperbarui melalui adapter proyek sebelum dry run.

## Pilih scope dan ikat bukti

1. Di [Project Context](../governance/PROJECT_CONTEXT.md) dan [Evaluation Design](../design/EVALUATION.md), sepakati profil aktif, check proyek, dan alasan tiap suite diperlukan. Target menerima `rag`, `inference`, `action`, `agentic`, `harness`, dan `ml_dl`. `PROF-RAG` mewajibkan `rag`. `PROF-ACTION` mewajibkan `action` untuk aksi deterministik, `agentic` untuk agent, atau keduanya untuk scope campuran; assessment sintetis CI memeriksa kesesuaian ini. Pilih suite lain sesuai perilaku dalam scope. Catat kontrol lain seperti privasi, audit dan UAT di bukti gate yang sesuai.
2. Isi `release-target.json` dari manifest yang disepakati. Target memuat proyek, environment, scope, mode, tipe rilis pilot atau rollout, profil, serta suite wajib. Kunci fingerprint komponen dari sumber independen dan SHA-256 byte file suite yang berisi ekspektasi serta ambang. Beberapa komponen dapat memiliki fingerprint berbeda. Fingerprint target gabungan adalah SHA-256 JSON target dengan key terurut, separator ringkas, UTF-8, dan tanpa escape ASCII. Isi `target_revision` dengan awalan `sha256:` dan hash gabungan itu.
3. Dalam `project.json`, rujuk target dan file suite serta capture untuk tiap pilihan. Isi SHA-256 byte tiap capture. Path relatif berangkat dari lokasi `project.json`. Hilangnya input suite yang dipilih menghasilkan Blocked, dan capture dari kandidat atau mode lain tertahan.
4. Jika tersedia, tautkan `gate_evidence` ke file bundle yang mengikuti [kontrak gate](../governance/GATE_EVIDENCE.md) dan merujuk target gabungan persis. Untuk fixture historis, `--at` menerima jam evaluasi sintetis. Mode `offline-replay` tetap memberi hasil teknis lokal, dengan verifikasi gate di sumber resmi sebagai prasyarat review.

Di pipeline proyek, gunakan [job GitLab evaluasi profil](ci/CI_CD.md). Job memanggil runner yang sama serta menyimpan subset bukti review dan report sebagai artifact.

## Baca hasil

| Output | Kegunaan |
| --- | --- |
| `REVIEW.md`, `review.json` | Verdict review G4, rekomendasi Go/No-Go, hasil suite terpilih, dan blocker. |
| `reports/`, `inputs/` | RUN-ID, TEST-ID, status, kontrol, expected/observed, hash laporan dan salinan input yang diperiksa. |
| `release-target.json`, `gate-target.json` | Target dan fingerprint gabungan untuk evaluasi gate. |
| `input-gate-evidence.json` | Salinan packet bukti gate yang disuplai, bila tersedia. |
| `replay-project.json` | Manifest lokal untuk mengulang bukti yang telah disalin ketika laporan semua suite tersedia. |

Suite gagal yang terverifikasi atau kontrol gate yang terbukti gagal menghasilkan **No-Go** lebih dulu. Capture atau bukti gate wajib yang belum lengkap menghasilkan **Hold**. G4 dapat siap direview ketika seluruh suite wajib lulus dan bukti G4 dari packet memenuhi kontrak. Validator tetap memerlukan bukti target, deployment/smoke, evaluasi/audit/UAT dan rehearsal rollback pada scope yang sama.

Rekomendasi **Go** untuk scope pilot/rollout memerlukan G4 yang siap, rekaman G4 terkini, kontrol dan recovery siap, serta `value-ready` yang sah. Rujukan `value-ready` membawa baseline dan keputusan nilai untuk scope itu, seperti ROI terukur atau rencana ukur pilot. Saat seluruh prasyarat rekomendasi terpenuhi, keputusan release yang masih absen dapat tetap dicatat Pending dalam proses resmi. Validator promosi tetap Hold sampai otorisasi yang sesuai tersedia. Dry run merekam rekomendasi lokal dan status persetujuan rilis aktual Not run. [Go/No-Go Record](../deploy/GO_NO_GO.md)

Exit **0** untuk rekomendasi Go dalam fixture, **2** untuk Hold, dan **3** untuk No-Go. Cek rincian per suite pada report meskipun hasil rekomendasi tertahan.

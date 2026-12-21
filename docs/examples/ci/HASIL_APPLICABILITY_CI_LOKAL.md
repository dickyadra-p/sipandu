# Bukti integrasi applicability ke CI · lokal sintetis

**18 Desember 2026 · Job YAML dijalankan sebagai shell lokal; GitLab runner dan upload artifact resmi Not run.**

Verifier membaca script dan daftar artifact dari `.scaffold_evaluate_profiles`, menjalankannya di checkout sementara dengan fixture sintetis, lalu membuat dan memeriksa arsip artifact lokal. Hash YAML yang diuji: `6b0ab71dfca7bde78a71a96731eef7eeeef7d89aea883d524c3e5c653fc817d0`. Hash report profil dan applicability dicocokkan dengan `ci-review.json` di dalam masing-masing arsip.

| Skenario | Exit | Verdict CI |
| --- | --- | --- |
| Profil lulus, applicability dan konfirmasi manusia fixture lengkap | 0 | Pass |
| Bukti gate profil kurang | 2 | Hold |
| Suite inference gagal pada kandidat | 3 | No-Go |
| Approval N/A pending | 2 | Hold |
| Suite gagal dan approval N/A pending | 3 | No-Go |
| Inventory hilang | 2 | Hold |
| Salah satu check inventory tidak ada di record | 2 | Hold |
| Record applicability hilang | 2 | Hold |
| Suite gagal dan inventory hilang | 3 | No-Go |

Jika manifest proyek tidak diberikan, job juga menghasilkan Hold dan `ci-review.json`; job tidak beralih ke contoh secara diam-diam. `REVIEW.md` menampilkan verdict gabungan di awal. `review.json` menyimpan hasil profil parsial; `ci-review.json` adalah hasil gabungan CI. Approval rilis tetap Not run. Unit test tambahan memeriksa minimum controls, kesamaan mode/profil/target inventory, serta artifact ketika input tidak tersedia.

Lane `sicepat testing` menjalankan fixture lintas repo pada snapshot SiPandu dengan checksum file implementasi yang cocok: **21/21** lulus (14 kasus CLI consistency dan 7 kasus wrapper CI). Fixture dan hasil tersebut masih lokal dan sintetis; tidak memberi approval release.

## Gap sebelum penggunaan nyata

1. Inventory disediakan proyek dan harus ditinjau terhadap semua kontrol dan profil terpicu. Kecocokan struktur dengan daftar yang diberikan belum membuktikan daftar tersebut lengkap.
2. Validator tidak mengotentikasi manusia, memverifikasi wewenang atau status terkini approval, atau menilai kebenaran isi evidence. Pemilik gate perlu memeriksa sumber resmi, delegasi dan perubahan material.
3. Mode offline replay tetap Hold untuk gate live. CI ini tidak mengeluarkan approval maupun mengizinkan deploy. Integrasi dengan sumber resmi dan target harus dirancang serta diuji sesuai kebijakan organisasi.
4. Job tersembunyi harus di-extend dalam pipeline proyek; ketiga input perlu dilindungi dan ditinjau. Pipeline existing yang hanya menyetel `SCAFFOLD_EVAL_PROJECT` akan Hold sampai manifest konsistensi dan inventory ditambahkan.
5. Uji ini tidak membuktikan runner GitLab resmi atau upload artifact di GitLab. Lakukan validasi terotorisasi pada runner resmi sebelum adopsi; data dan approval pada contoh ini sintetis.

Jalankan ulang dengan `python3 tools/evaluation/verify_gitlab_job_local.py --output /lokasi/direktori-baru`. Rincian penggunaan dan kontrak inventory tersedia di [referensi CI](CI_CD.md#job-evaluasi-profil-offline).

Catatan: laporan di atas merekam job sebelumnya. Job terbaru memerlukan katalog dan binding; lihat [latihan binding](../CANDIDATE_BINDING_OFFLINE.md). Hasil runner GitLab resmi untuk perubahan terbaru tetap belum diuji.

# Kontrol minimum dan kontrol per profil AI

Pakai seluruh kontrol minimum pada setiap proyek AI. Tambahkan semua profil yang berlaku pada use case dan scope rilis. Proyek dengan beberapa profil menjalankan gabungan kontrol yang dipicu. Terapkan tier risiko di [Workflow](WORKFLOW.md) untuk kedalaman bukti dan keterlibatan reviewer.

## Kontrol minimum

| ID | Kontrol wajib | Bukti minimum | Tahap review |
| --- | --- | --- | --- |
| CTRL-01 | Tujuan, batas penggunaan, pengguna, output, outcome dan pemilik keputusan | Problem Statement, baseline atau rencana ukur yang disetujui, target dan PRD rujukan | G1 |
| CTRL-02 | Inventaris sistem, data, akses dan risiko | Klasifikasi, tujuan pemrosesan, aliran ke pihak ketiga jika berlaku, hak akses minimum, pemilik risiko dan mitigasi | G1–G2 |
| CTRL-03 | Kriteria penerimaan yang disepakati sebelum kandidat diuji | Metrik, ambang, skenario normal/gagal, kriteria blocker dan bukti review pemilik | G2 |
| CTRL-04 | Perubahan dan konfigurasi yang bisa ditelusuri | PRD/REQ/AC → Intent/Plan → task/MR → TEST/RUN → kandidat. Catat versi model, prompt, dataset, rule, workflow atau konfigurasi yang dipakai | G2–G4 |
| CTRL-05 | Review rekan dan evaluasi yang dapat diulang | Reviewer, test sesuai profil, hasil dan keterbatasan, audit kontrol, serta rujukan bukti untuk kandidat yang sama | G3–G4 |
| CTRL-06 | Keputusan penggunaan dan mekanisme pemulihan | Pemilik keputusan, scope dan fingerprint, fallback atau pause, operator, bukti rehearsal yang relevan dan jadwal pengukuran outcome. Sebelum menjadi layanan live, rollout dan rollback harus siap | G5 dan operasi |

## Profil tambahan

| ID | Profil dan pemicu | Pemeriksaan dan bukti tambahan |
| --- | --- | --- |
| PROF-DATA | Analitik, prediksi atau batch yang mengolah data | Lineage, kualitas dan freshness, akses sesuai peran, split yang menghindari kebocoran bila melatih/menguji model, bias/drift yang relevan dan rerun idempoten. |
| PROF-GEN | Klasifikasi, ekstraksi, ringkasan, atau keluaran generatif serupa | Rubrik per kelas/field, kasus ambigu dan kritis, validasi schema, abstain/fallback, serta kualitas dan biaya per hasil yang diterima. |
| PROF-RAG | Retrieval dari dokumen, indeks atau sumber eksternal | Izin di sumber hingga output, isolasi tenant dan cache, dukungan sitasi, versi indeks serta propagasi penghapusan bila berlaku. |
| PROF-ACTION | Agent, API atau n8n yang dapat menulis data atau memicu efek samping | Izin per tool, pengguna dan aksi, validasi parameter, konfirmasi manusia sesuai dampak, idempotensi, log audit dan mekanisme stop. |
| PROF-SENSITIVE | Data pribadi, pemrosesan oleh vendor, atau keputusan berdampak tinggi | Review Data Owner dan Security/Privacy, minimalisasi dan retensi, syarat pemrosesan pihak ketiga, pengawasan manusia, dan review independen bila risiko mengharuskan. |
| PROF-EXPOSURE | Aplikasi customer-facing, UI yang dirilis ke pengguna, atau operasi kritis | UAT yang representatif, aksesibilitas untuk UI, kapasitas dan monitoring per cohort, canary serta rehearsal rollback sesuai dampak. |

Pakai [matriks pemeriksaan dan bukti tiap gate](ENGINEERING_STANDARD.md) untuk menerjemahkan baseline dan profil tersebut ke check MR, staging dan rilis.

## Memilih dan memverifikasi

1. Di G1, catat use case, tier, calon profil dan owner di [Project Context](PROJECT_CONTEXT.md). Di G2, rinci penerapan per kontrol di [Risk Register](RISK_REGISTER.md), dan tetapkan pemeriksaan wajib, ambang, reviewer dan bukti yang diperlukan. Untuk tiap profil yang dipicu, pilih pemeriksaan yang memang sesuai. Jika pemeriksaan khusus tidak berlaku, catat alasannya beserta review pemilik domain.
2. Untuk kontrol minimum, sesuaikan bentuk buktinya dengan jenis pekerjaan dan fase. Eksperimen offline punya cara menghentikan run serta memulihkan dampak yang sesuai. Kontrol rollout produksi jatuh tempo sebelum fitur dipromosikan. Jika applicability belum jelas, tandai TBD, tentukan siapa yang memutuskan, dan tahan persetujuan tahap yang membutuhkan bukti itu.
3. Di G4, rujuk hasil, versi dan coverage untuk fingerprint yang sama. Di G5, kontrol wajib yang gagal menghasilkan rekomendasi No-Go. Bukti wajib yang hilang atau usang menghasilkan Hold sampai bukti yang sah tersedia. Pengecualian hanya berlaku untuk kontrol yang memang boleh dikecualikan menurut kebijakan. ROI tidak menggantikan kontrol wajib.


## Adopsi sesuai profil dan konfirmasi applicability

Mulai dari seluruh CTRL-01–CTRL-06 dan pilih semua PROF-ID yang benar-benar dipicu. Ringankan pekerjaan dengan menautkan bukti existing yang valid dan hanya merinci check kondisional yang berlaku; jangan menghilangkan kontrol minimum atau mengubah standar kebijakan. Tentukan scope, tahap, data, aksi, lingkungan dan revisi kandidat terlebih dahulu. Jika pemicu profil belum diketahui, catat `TBD` dan lakukan pendalaman; kekurangan bukti tidak berarti N/A.

**Agent menilai, manusia mengonfirmasi:**

1. Untuk tiap usulan check kondisional `N/A`, agent mengidentifikasi ID check/PROF, scope, versi dan sumber yang mendukung ketidakberlakuan, batas observasi, konsekuensi jika asumsi salah dan pemicu review ulang. Sumber dapat berupa desain dan konfigurasi efektif yang terverifikasi, code/CI atau kontrak yang relevan. Klaim tanpa bukti, sampel yang tidak mewakili, atau sekadar tidak adanya hasil test tidak cukup.
2. Agent mengajukan rekomendasi kepada **pemilik domain yang berwenang**. Lead memeriksa dampak lintas profil; Data Owner, Security/Privacy, QA atau release owner terlibat sesuai risiko dan wewenangnya. RACI atau delegasi proyek menentukan siapa yang menyetujui. Rekomendasi agent bukan approval dan ketiadaan respons bukan persetujuan.
3. Catat review manusia dan rujukan sah di [Risk Register](RISK_REGISTER.md) dan [Approval Log](APPROVALS.md): alasan, evidence dengan versi/scope, mode synthetic/live, identitas dan peran reviewer manusia, keputusan, waktu berlaku, state dan fingerprint atau revisi yang ditinjau. Persetujuan sintetis hanya untuk latihan. Check yang ditandai `N/A` tanpa keputusan manusia yang berlaku adalah `TBD`/Hold pada gate yang membutuhkannya.
4. Jika konfigurasi, data, scope, profil, kandidat atau kebijakan berubah material, tandai keputusan terdahulu superseded dan minta penilaian serta konfirmasi baru. `N/A` untuk check kondisional berbeda dari pengecualian untuk kontrol yang berlaku. Pengecualian hanya dapat mengikuti kebijakan organisasi; CTRL minimum tidak boleh dinyatakan N/A untuk menghindari kewajiban.

Contoh: proyek pencarian memakai corpus dan ACL, tetapi konfigurasi kandidat yang diverifikasi tidak memiliki cache. Agent dapat mengusulkan N/A **hanya untuk check cache**, dengan bukti desain dan konfigurasi efektif serta batas scope. Lead atau pemilik domain yang ditunjuk meninjau dan mengonfirmasi. Check akses corpus, sitasi dan fallback tetap berlaku jika terpicu. Saat cache diaktifkan, penilaian cache harus diulang.

Validator konsistensi dapat memeriksa **struktur** rekaman applicability yang secara eksplisit disuplai; ia tidak dapat memastikan daftar check lengkap, kebenaran bukti, otoritas manusia, atau status terbaru sumber. Gate reviewer memverifikasi semua itu pada sistem berwenang. [Contoh lokal](../examples/APPLICABILITY_OFFLINE.md).

[Usulan check berdasarkan profil](../examples/PROFILE_MAPPING_OFFLINE.md) menyediakan bantuan offline yang bersifat proposal; pemicu, kelengkapan dan keputusan tetap direview manusia.

Job CI sintetis menegakkan topik seed yang dipicu profil/suite melalui katalog berversi dengan hash terpin. Katalog ini provisional, belum membuktikan seluruh risiko proyek dan bukan pengganti review domain atau kebijakan resmi. [Kontrak katalog dan binding](../examples/CANDIDATE_BINDING_OFFLINE.md).

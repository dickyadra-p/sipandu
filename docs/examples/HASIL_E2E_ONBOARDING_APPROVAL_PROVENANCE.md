# Validasi lokal: onboarding, approval dan provenance sintetis

Catatan tindak lanjut: gap traceability yang dicatat pada hasil historis ini telah ditangani untuk fixture lokal; lihat [latihan dan batas terbaru](ci/TRACEABILITY_OFFLINE.md). Sumber dan approval resmi tetap belum diverifikasi.

Latihan ini menggunakan **contoh sintetis**, bukan proyek produksi, PRD resmi, approval manusia, runner GitLab resmi atau staging AWS. Tujuannya memeriksa hubungan dan batas bukti sebelum uji lebih lanjut. Tidak ada perubahan ClickUp atau deployment.

## Hasil dan bukti

| Tahap | Hasil pada fixture | Batas |
| --- | --- | --- |
| G1 · PRD | Preflight PRD sintetis memeriksa 15 bagian. Contoh field hilang menghasilkan Blocked; kondisi kedua field lengkap dengan PM selectable menghasilkan Pass fixture. | Preflight Registry, PRD resmi dan sign-off sebenarnya Not run. |
| G2 · Intent–Plan | Context Circuit fixture versi `2.6.0-sicepat.1` membuat Intent `i100` dan Plan `p1000`; pemeriksaan Plan lulus. | ID dan permintaan eksekusi adalah sintetis, bukan mandat manusia nyata. |
| G3 · Kandidat | Build Go A, config dan corpus pada latihan lokal dicocokkan byte-nya ke manifest G3. | Model, prompt dan capture lain adalah fixture; aplikasi Go adalah pencarian deterministik, bukan layanan LLM yang dievaluasi end-to-end. |
| G4 · Evaluasi | Replay suite sintetis: RAG 53, inference 6 dan harness 9 check Pass. Binding, assessment, applicability, provenance dan approval fixture siap direview; verdict CI gabungan Pass. | Capture replay diberi fingerprint kandidat secara sintetis dan tidak terbukti berasal dari eksekusi binary Go A. Status applicability bukan hasil uji tiap kontrol. |
| G5 · Keputusan dan pemulihan | Keputusan fixture terbatas merekomendasikan Go pilot; simulasi rollback A → B → A menghasilkan Pass → Fail → Pass, pemulihan sekitar 0,123 detik. | Persetujuan release nyata Not run. Angka baseline/ROI merupakan skenario sintetis, bukan pengukuran bisnis. |

ZIP sumber bersih yang diuji memuat 207 file dan SHA-256 `123c906a652f1c67a5508bfda259faf5874f11b2e314f4d7d0aef6bd7adb1c76`. Kandidat fixture memakai source commit Go `94316061b9ca79c77750487ac5ce8c575f8aef6f`, fingerprint `5c9367280a5bdc8bf48f7f1dd2dbc463c142ebcc8ee6a9d25d156436b868d201` dan target `sha256:3ccc12d6a5a6f52ae6b2d298edd021ea49c1b63c715efb2d00ec2ece344c4cc9`. Nilai ini mengidentifikasi latihan, bukan kandidat release SiCepat.

## Variasi keputusan sintetis

| Skenario | Verdict gabungan |
| --- | --- |
| Fixture lengkap | Pass untuk review; approval aktual Not run |
| Mandat sumber fixture dicabut | Hold |
| Klaim artefak pada target tidak cocok | Hold |
| Kontrol smoke fixture gagal pada kandidat dengan binding/provenance fixture yang cocok | No-Go |

Regresi salinan bersih: 197 tes tools, evaluation dan lima suite; 56 skenario job YAML lokal serta 24/24 fixture HITL lintas testing lulus sesuai ekspektasi. Job ini disimulasikan lokal, bukan dijalankan atau diunggah di GitLab resmi.

## Gap sebelum uji runner resmi atau proyek nyata

1. **Traceability PRD–Intent–Plan belum benar-benar diikat oleh adapter approval.** Policy fixture masih memakai subject statis `fixture://prd@v1`, `fixture://intent@v1` dan `fixture://plan@v1`; ia belum memverifikasi hash PRD latihan atau ID/revisi `i100`/`p1000`. Pass pada masing-masing langkah bukan bukti keterhubungan end-to-end. Perlu target subject independen dan uji mismatch sebelum mengklaim penutupan traceability.
2. Receipt provenance dibuat oleh fixture yang sama; file source sintetis belum terbukti sebagai isi commit dan target adalah klaim, bukan observasi deployment. Perlu sumber build, capture dan target yang independen serta tepercaya.
3. Capture suite adalah replay sintetis yang diberi identitas kandidat. Perlu adapter yang membuktikan capture benar-benar berasal dari kandidat dan corpus/ACL yang dinilai. Profil GEN pada contoh juga belum mempunyai bukti evaluasi generatif aktual hanya karena topiknya tercantum Applicable.
4. Adapter approval hanya membaca snapshot fixture. Identitas, RACI/delegasi, status dan pencabutan perlu diverifikasi ke sumber resmi; multi-event saat ini ditahan ambigu. Peran dan expiry fixture bukan kebijakan SiCepat.
5. Baseline, ROI, UAT, reviewer, target operasi dan keputusan G4/G5 proyek nyata belum ada. Katalog masih provisional. Validasi job terbaru dan artifact pada runner GitLab resmi juga belum dilakukan.

Untuk proyek atau release nyata, rekomendasi tetap **Hold** sampai pemilik proyek menutup bukti dan keputusan yang berlaku. [Rencana verifikasi](../governance/VERIFICATION_ROADMAP.md) · [Kontrak approval](ci/APPROVAL_SOURCE_OFFLINE.md) · [Kontrak provenance](ci/PROVENANCE_OFFLINE.md)

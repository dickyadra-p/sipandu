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

## Latihan lanjutan: tim dua orang dan kontrol kompensasi

Latihan lokal baru memakai PRD onboarding sintetis, Context Circuit fixture, build Go dan data replay. Engineer A dan B adalah **identitas fixture**, bukan orang atau approval nyata: A merangkap pembuat kandidat dan penerbit pin; B direpresentasikan sebagai reviewer dan pemilik risiko yang mengonfirmasi kompensasi. Bukti kompensasi adalah file sintetis dengan hash yang diikat ke konfirmasi. Registry yang diperiksa tetap sintetis dan `actual_approval` adalah `Not run`.

| Tahap | Hasil run lokal | Batas |
| --- | --- | --- |
| G1 | Preflight sintetis: 15 bagian; dua field dan PM lengkap menghasilkan Pass fixture; field hilang menghasilkan Blocked. Hash PRD `76c02a26f8acb9128d1f0548b5355d393afa984ba1e446a4869615c2bc6c415b`. | Registry SiCepat dan sign-off aktual tidak diperiksa. |
| G2 | CLI fixture Context Circuit `2.6.0-sicepat.1`, Intent `i100`, Plan `p1000`, check lulus. PRD, snapshot approved Intent dan Plan diikat crosswalk pada evaluasi. | Permintaan dan approval adalah data simulasi. |
| G3 | Build A dari source commit fixture `33a1cf822c600f79d3326e2487ef0161433eb87e`. Hash build, config dan corpus dicocokkan dengan manifest A saat menyiapkan binding suite. | Receipt/provenance adalah fixture dan tidak membuktikan rantai build independen. |
| G4 | RAG, inference dan harness replay Pass; pin, traceability dan approval fixture siap direview, dengan perangkapan peran dan kompensasi yang diterima secara struktural. | Capture dipasang ulang fingerprint-nya untuk replay; belum terbukti dihasilkan oleh binary Go. Tidak ada penilaian LLM online. |
| G5 | Simulasi A → B → A menghasilkan Pass → Fail → Pass; A dipulihkan dengan manifest sama dalam sekitar 0,97 detik. ROI dasar dan keputusan pilot adalah data sintetis; rollout tidak terukur tetap Hold. | Keputusan release nyata `Not run`. Fingerprint manifest rollback dan fingerprint binding suite berbeda; hubungan hash komponennya diperiksa, tetapi keduanya belum disatukan dalam satu record keputusan G5. |

Fingerprint binding suite adalah `3cf284e4c2926b21a99f5fcc6f83e940973b1c082c55dd329bdd10ae473ba1c4`; fingerprint manifest A untuk rollback adalah `b3dbd13a193db750ea8e0326ac6bbff57173c2dcf845fbff0f6cef12d0aac4d6`. Keduanya memakai skema berbeda dan **tidak boleh dianggap sama**. Registry dan crosswalk pada skenario Pass masing-masing berhash `6b6d1d74190f9c81ed753bd34f33cf2d21dce823bf56c74550164ca29e3e9530` dan `381ebd988d4ba9efb1ac91ea34635b37072bedf1df5f8631163aa246a16a4741`.

| Skenario pada kandidat sintetis | Verdict CI review |
| --- | --- |
| Perangkapan peran dengan bukti dan HITL fixture lengkap | Pass untuk review; approval aktual Not run |
| Konfirmasi kompensasi dicabut, bukti diubah, atau fingerprint konfirmasi salah | Hold |
| PRD berubah setelah crosswalk dibuat | Hold |
| Kontrol wajib gagal | No-Go |
| Kontrol wajib gagal dan konfirmasi dicabut | No-Go; pin dan traceability Hold |

### Gap tindak lanjut

1. Buat hubungan yang dapat diverifikasi dari fingerprint binding suite, manifest A, target rollback, dan keputusan G5 yang sama. Hingga itu ada, hasil G5 terintegrasi untuk kandidat suite **belum terbukti**, meskipun tiga hash komponen cocok.
2. Capture replay dan receipt masih sintetis; validasi sumber independen yang membuktikan build, eksekusi capture, target dan versi corpus/ACL aktual sebelum proyek nyata.
3. Penilaian kelayakan kompensasi, identitas/mandat dan konfirmasi HITL belum diverifikasi ke sumber resmi. Pass fixture tidak menggantikan keputusan pemilik risiko, G4 atau G5.
4. Arsip output fixture menyimpan sejumlah path relatif terhadap direktori sementara saat run. Hash arsip membuktikan isi yang disimpan, tetapi arsip belum dapat direplay langsung setelah direktori sementara dibersihkan; gunakan skrip run yang menyiapkan ulang fixture atau desain paket bukti yang portabel.
5. Nilai baseline, ROI, kesiapan operasional dan acceptance pengguna di latihan adalah hipotesis sintetis; validasi dari pengukuran dan pemilik proyek sebelum rekomendasi nyata. Uji ini lokal, bukan job runner GitLab resmi atau staging.

## Pengikatan G5 dan bukti portabel pada run berikutnya

Run sintetis berikutnya membuat paket portabel berisi binding suite, salinan komponen A, PRD/Intent–Plan, review suite dan pin dua orang, log target A → B → A, hasil G5/ROI, serta `decision.json` yang mengikat hash dan kedua fingerprint. Paket diverifikasi ulang setelah ZIP diekstrak ke direktori baru. Ini menutup gap **konsistensi hubungan dan portabilitas verifikasi bukti untuk fixture ini**; arsip historis pada bagian sebelumnya tetap memiliki path sementara.

Pada run ini fingerprint kandidat suite `04929a2290c6ac1d7cea7cfeddda8aa5f973e2b7d47fce73b264789e2b31db09` dan fingerprint manifest A `ec718689af755318a0d1e51031fe30773c6432dca4042217eca08465a25a241b` tetap berbeda karena rumusnya berbeda. Verifier menghitung ulang kedua identitas, mencocokkan source commit dan hash build/config/corpus, memeriksa fingerprint suite dan capture, memastikan target rollback kembali ke manifest A, lalu memastikan record G5 merujuk CI review, manifest A, ringkasan rollback, keputusan recovery, dan ROI yang diperiksa. HITL kompensasi dalam paket tetap fixture.

| Pemeriksaan paket yang diekstrak | Hasil |
| --- | --- |
| Paket lengkap dengan hash packet yang dipin | Ready for human review |
| Pin packet salah atau file bukti diubah | Hold |
| Fingerprint rollback atau kandidat pada keputusan diubah, bahkan setelah inventory diperbarui | Hold |
| Konfirmasi fixture dicabut, bahkan setelah hash terkait di record diperbarui | Hold |

Rollback sintetis A → B → A adalah Pass → Fail → Pass, dengan pemulihan lokal sekitar 0,14 detik. Evaluasi profile fixture lengkap dan kasus negatif tetap dilakukan pada run baru; 82 unit test evaluation lulus. Rekomendasi `Go limited pilot (synthetic)` adalah hasil skenario ROI dan G5 **sintetis**, sedangkan `actual_approval` tetap `Not run`.

Untuk membuat dan memverifikasi paket dari **dry run dan ZIP fixture yang sesuai**:

```sh
python3 tools/evaluation/package_portable_g5.py --dry-run /path/dry-run \
  --fixture-zip /path/pass-fixture.zip --output /path/new-packet
# Simpan packet_sha256 dari hasil pada kanal terpisah yang dipercaya.
python3 tools/evaluation/verify_portable_g5.py --root /path/new-packet \
  --expected-packet-sha256 HASH_PACKET_DARI_SUMBER_TEPERCAYA
```

Direktori output harus baru. Setelah dipindahkan atau diekstrak, gunakan verifier SiPandu tepercaya dan hash packet yang disediakan terpisah. Hash yang dihitung dari paket yang baru diterima sendiri hanya memeriksa konsistensi, bukan keaslian sumber. Verifier membaca salinan lokal yang diinventarisasi dan tidak bergantung pada path temporer di record aslinya. Paket mendukung **verifikasi ulang bukti yang disimpan**, bukan menjalankan ulang seluruh CI, membuktikan capture berasal dari binary, atau membuktikan provenance/approval manusia. Pin packet tepercaya, sumber build dan capture, serta identitas dan keputusan HITL resmi tetap perlu diselesaikan pada integrasi nyata; keputusan release nyata tetap Hold/Not run sampai bukti yang berlaku tersedia.

# Rencana kesiapan: katalog, approval, provenance, pilot dan runner

Ini rencana generik untuk ditinjau owner, bukan bukti bahwa integrasi sudah tersedia atau izin sudah diberikan. Pekerjaan awal dapat dilakukan lokal dengan fixture sintetis; akses sistem resmi, pengujian pada runner, perubahan pipeline, staging dan operasi mengikuti izin serta proses proyek. **Tidak ada keputusan live otomatis hanya karena fixture lulus.**

## Urutan dan dependensi

| Langkah | Hasil yang dituju | Penanggung jawab yang perlu ditunjuk | Prasyarat keluar |
| --- | --- | --- | --- |
| 1. Katalog dan profil | Policy seed dan matriks applicability yang direview | Policy owner, AI Lead, Security/Data/domain owner sesuai profil | Pemicu, kontrol, N/A, versi dan bukti disepakati; negative tests siap |
| 2. Provenance kandidat | Identitas source → build → material → capture → target dapat diverifikasi | Build/platform owner, AI Lead, Security, evaluator owner | Trusted identity/attestation dan binding tervalidasi; mismatch ditahan |
| 3. Approval resmi | Referensi keputusan dari sumber berwenang dan diverifikasi read-only | SOP/PM owner, Context Circuit owner, identity/RACI owner, gate owner, platform | Mandat, sumber, freshness, pencabutan dan contract diuji; reviewer manusia tetap memutuskan |
| 4. Proyek pilot | Bukti bisnis dan teknis proyek low-risk untuk G1–G5 | Business Owner, PM, AI Lead, QA, Data/Security dan operator sesuai scope | Scope pilot, kriteria, UAT, bukti dan persetujuan dinilai oleh pemilik |
| 5. GitLab resmi | Job dan artifact terverifikasi pada runner resmi untuk kasus yang disepakati | GitLab/runner owner, CI maintainer, QA/Lead | Hasil dan artifact dinilai dari sumber resmi; perbedaan dengan lokal ditutup |

Langkah 2 dan 3 dapat dirancang paralel setelah scope dan policy jelas. Langkah 5 dapat melakukan latihan fixture sebelum pilot live, tetapi bukti pilot/approval tidak menjadi valid hanya karena runner hijau. Tahap operasional aktual memerlukan otorisasi terpisah sesuai scope.

## 1. Sahkan katalog dan review pemetaan

- **Input:** [review katalog](CONTROL_CATALOG_REVIEW.md), kontrol minimum, profil, scope dan sumber proyek. Tetapkan pemilik kebijakan dan versi/hash yang dilindungi; definisikan proses perubahan dan kompatibilitas.
- **Kerja:** review seluruh pemicu, status unknown, kontrol lintas profil, risiko yang tidak ada di seed dan bukti N/A. Rancang parity mapper/catalog serta pemisahan aksi deterministik dari suite agentic. Catat pembagian gate dan sumber independen inventory.
- **Verifikasi:** minimal uji profil yang dihilangkan dari target, assessment tidak lengkap/konflik, source berubah, katalog salah/diubah, kondisi N/A tidak disetujui, profil multi-trigger, dan aksi non-agent. Kasus invalid harus Hold, bukan otomatis Go. Pastikan kontrol wajib yang benar-benar gagal dan terikat tetap No-Go.
- **Bukti keluar:** keputusan policy owner@revisi; mapping setiap profil/check ke sumber, gate, owner, test dan kriteria; laporan test serta hash katalog yang direview. Pemetaan tidak dapat membuktikan risiko yang tidak diidentifikasi.

## 2. Verifikasi provenance dari source sampai kandidat terpakai

**Kondisi sekarang:** `candidate_binding.py` membandingkan byte dan identitas **sintetis**. Fingerprint pada file capture dapat ditulis oleh pembuat fixture. Ini tidak membuktikan build benar-benar berasal dari commit atau capture dihasilkan artefak tersebut.

Desain yang perlu divalidasi bersama platform:

1. **Source → build:** ambil source commit dari metadata pipeline yang dipercaya; verifikasi event/repo, protected ref dan identitas runner/build service sesuai kebijakan. Build menghasilkan artefak immutable/digest dan rujukan job.
2. **Build → materials:** record bahan material yang memengaruhi perilaku dan versinya: konfigurasi, dependency, model/provider version yang dapat diverifikasi, prompt, dataset/corpus/index, policy/tool dan evaluator; tandai nilai yang tidak bisa dipin dan risiko residunya. Referensi rahasia, bukan isi rahasia, masuk evidence.
3. **Build → execution → capture:** adapter yang berwenang merekam identitas artefak yang benar-benar dieksekusi, environment/scope, waktu, versi suite/threshold dan hash capture. Validasi integritas serta sumber; label kandidat di payload saja tidak cukup.
4. **Promotion → target:** verifikasi identitas artefak yang dipromosikan dan yang berjalan pada target serta perbedaan konfigurasi yang diizinkan, dengan bukti dari control plane/runner yang berwenang. Catat hubungan G4→G5 dan invalidate bukti saat perubahan material.
5. **Recovery:** rujuk baseline known-good, operator, state dan hasil smoke pascapemulihan; bedakan rehearsal lokal dengan lingkungan target.

**Uji yang diwajibkan dalam desain:** source/build diganti; capture dilabel ulang; artefak berbeda pada target; config/model/corpus berubah; sumber attestasi tidak tersedia atau revoked; evidence kedaluwarsa; perubahan environment yang belum direview. Semuanya Hold sampai diverifikasi. Kontrol wajib yang terverifikasi gagal pada kandidat terikat → No-Go. Catat trust boundary, identitas layanan, masa berlaku dan mekanisme audit. Format attestation dan mekanisme identitas dipilih setelah platform mengonfirmasi kapabilitas; dokumen ini tidak mengklaim telah tersedia.

**Bukti keluar:** rujukan immutable source, job/run, identitas builder, digest/material manifest, provenance terverifikasi, capture record, target aktual, hasil negative tests, dan persetujuan reviewer. Jangan simpan credential atau data sensitif dalam artifact.

## 3. Rancang dan verifikasi approval dari sumber resmi

Kontrak rinci ada di [APPROVAL_VERIFICATION.md](APPROVAL_VERIFICATION.md). Kerjakan dengan identitas layanan read-only dan hak minimum setelah owner sumber mengonfirmasi mekanisme akses. Tidak mengirim atau membuat approval.

| Keputusan | Sumber yang harus dikonfirmasi | Pemeriksaan sebelum menerima bukti |
| --- | --- | --- |
| G1 PRD | Doc/Registry dan sign-off sesuai SOP SiCepat | PRD ID@revisi, scope, status keputusan dan identitas/mandat bisnis/IT yang berlaku |
| G2 | Record Intent–Plan native dan sumber keputusan yang ditetapkan proyek | Approval Intent, permintaan planning dan permintaan execute adalah tiga fakta terpisah; cocokkan urutan, revisi, actor dan mandat |
| Applicability | Sumber keputusan pemilik domain yang disepakati proyek | Check kondisional, alasan, sumber pendukung, scope, tanggal, state dan re-evaluation trigger |
| G4/G5 | Sumber keputusan QA/domain, Business Owner, Lead dan release owner sesuai RACI | Scope, kandidat, environment/window, keputusan eksplisit, kewenangan dan perubahan/revocation setelah keputusan |

**Tahapan:** (a) owner menyetujui daftar sumber dan RACI/delegasi; (b) definisikan request/snapshot teredaksi dan kredensial read-only; (c) bangun adapter serta verifikasi actor dan mandat dari sumber yang ditunjuk, bukan klaim pada payload; (d) jalankan fixture dan contract tests terhadap salinan/akses yang diotorisasi; (e) minta gate owner membandingkan hasil adapter dengan keputusan sumber.

**Uji negatif:** sumber unreachable, pagination parsial, konflik, data usang, keputusan revoked/superseded, scope/target/revisi salah, actor tidak dikenal, role dicabut, jam tidak valid dan sumber yang tidak mendukung verifikasi. Catat error sebagai Hold, bukan persetujuan atau penolakan manusia. Fixture positif hanya `Ready for human review`; approval aktual tetap Not run sampai diverifikasi di sumber dan dicatat owner.

**Bukti keluar:** kontrak sumber, persetujuan akses, versi adapter, policy/roster ref, hasil test teredaksi, rujukan keputusan immutable, waktu fetch, reviewer dan hasil pemeriksaan. Jangan mengarang endpoint atau peran yang belum dikonfirmasi.

## 4. Validasi fixture dan satu pilot nyata

1. Pilih proyek dan kandidat dengan Business Owner/Lead; scope, baseline, outcome, sensitivitas, aksi, risiko dan data dinilai sebelum mengisi profil. Mulai dengan fixture sintetis untuk memvalidasi format dan kasus negatif.
2. Review PRD resmi dan Intent–Plan sesuai SOP; bekukan evaluasi sebelum kandidat dinilai. Tetapkan dataset yang diizinkan, threshold, ukuran sampel, metrik per segmen, biaya dan rencana ukur ROI.
3. Pada kandidat yang sama, kumpulkan bukti MR/build, suite sesuai perilaku, audit, UAT dan operasi; konfirmasi apa yang dilakukan versus hanya direncanakan. Untuk RAG, gunakan holdout dan ACL yang benar-benar mencerminkan corpus/proyek; bila tidak ada RAG jangan memaksakan suite.
4. Tetapkan baseline rollback, operator, kondisi mulai/stop, state yang perlu dipulihkan dan lingkungan yang diizinkan; rehearsal hanya setelah otorisasi yang sesuai. Hasil lokal bukan bukti staging AWS.
5. Review G4/G5 oleh pemilik berwenang, catat alternatif pilot terbatas, outcome/ROI, risiko residu dan keputusan. Kekurangan wajib berarti Hold; kegagalan wajib terverifikasi pada kandidat berarti No-Go.

**Bukti keluar:** PRD/Intent/Plan dan keputusan@revisi, assessment seluruh profil, source/evidence provenance, hasil per test dan segmen, data/threshold, security/UAT sesuai scope, rehearsal dan keputusan manusia. Tidak ada baseline, UAT, approval atau kelayakan ROI proyek nyata yang diasumsikan dari contoh onboarding.

## 5. Verifikasi fixture pada runner GitLab resmi

**Kondisi saat dokumen ditulis:** job terbaru dengan enforcement katalog/binding baru diuji lokal; hasil itu tidak membuktikan perilaku runner resmi. Artifact pipeline #303009 sebelumnya belum terverifikasi. Periksa status dan akses saat pekerjaan runner benar-benar diizinkan; jangan mengasumsikan artifact masih ada atau pipeline berhasil.

1. Siapkan repo/branch fixture sintetis dan CI config yang direview, dengan image/tool versions, variable protection, sumber katalog dan binding, runner tag/permission serta artifact retention. Tentukan siapa yang boleh menjalankan job dan biaya/dampaknya.
2. Setelah otorisasi yang berlaku, jalankan minimal Pass, Hold karena profil/check hilang, Hold karena binding salah, No-Go untuk kontrol wajib gagal pada kandidat terikat, dan Hold untuk kegagalan tanpa binding. Sertakan approval pending/revoked dan artifact absent/expired jika relevan. Simulasi tidak membuat approval atau deploy.
3. Dari sumber resmi, catat pipeline/job URL, runner identity, source commit, konfigurasi/katalog hash, exit/verdict, waktu, retensi dan artifact checksum. Unduh artifact yang diizinkan dan periksa isi serta referensi hash antar-report, target dan kandidat. Jangan hanya mengandalkan warna pipeline atau HTTP sukses.
4. Bandingkan kasus/fixture/commit/versi yang sama dengan lokal; jelaskan perbedaan environment dan kegagalan. Jika artifact hilang, tidak dapat diakses, tidak cocok atau job dibatalkan: **Not verified/Hold**, bukan Pass. Simpan bukti tersanitasi sesuai klasifikasi.
5. Gate owner meninjau hasil; pencatatan bukti runner tidak mengubah persetujuan G4/G5. Putuskan tindak lanjut dan retest sebelum adopsi.

**Bukti keluar:** laporan per kasus, hash artifact dan input, manifest file, perbandingan lokal-resmi, status gap, owner dan retest. Uji runner fixture tidak sama dengan deployment staging atau penilaian produk nyata.

## Stop condition umum

Hentikan promosi jika sumber atau kewenangan belum dapat diverifikasi, profil yang relevan belum ditentukan, kandidat/evidence tidak cocok, atau kontrol wajib belum memiliki bukti. Pekerjaan lokal dapat dilanjutkan dengan fixture tanpa menciptakan approval fiktif. Go/No-Go dan tindakan pada sistem nyata tetap oleh pemilik berwenang.

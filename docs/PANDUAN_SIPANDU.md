# Mengenal dan menggunakan SiPandu

SiPandu adalah kerangka kerja untuk membantu tim SiCepat merencanakan, membangun, menguji dan meninjau proyek AI. Isinya template, prompt untuk mengadaptasi template, panduan kerja agent, kontrol, dan alat latihan pemeriksaan bukti. **Rekomendasi agent dan hasil fixture bukan persetujuan manusia maupun jaminan produk siap rilis.**

## Mulai dari kebutuhan

Seorang engineer yang baru bergabung dapat mengikuti langkah berikut:

1. Baca [Project Context](governance/PROJECT_CONTEXT.md) dan [workflow](governance/WORKFLOW.md). Tentukan masalah, pengguna, pemilik, baseline, target, ruang lingkup, batas data dan tindakan. Tandai hal yang belum diketahui sebagai pertanyaan, bukan fakta.
2. Untuk repo yang sudah berjalan, minta agent membaca [PROJECT_ADAPTATION.md](../PROJECT_ADAPTATION.md) dalam mode REVIEW. Periksa usulan perubahan dan acceptance criteria bersama pemilik proyek. Untuk proyek baru, gunakan template terkait fase.
3. PM mengikuti [preflight PRD](PRD.md#checklist-preflight-registry-prd) dan SOP SiCepat. BRD dan problem statement membantu discovery; PRD resmi dan sign-off tetap pada sumber SOP. Buat atau ubah record eksternal hanya dengan otorisasi yang berlaku.
4. Tautkan PRD@revisi ke Intent–Plan native Context Circuit. Presentasikan Intent dan Plan; catat approval Intent, permintaan planning dan permintaan execute sesuai [integrasi dan mandat](governance/INTEGRATION.md). Wewenang ditetapkan proyek; keberadaan Plan bukan approval.
5. Pilih seluruh kontrol minimum dan profil yang dipicu perilaku/data/dampak. Usulkan N/A hanya untuk check kondisional dengan alasan, bukti dan batas; pemilik domain berwenang mengonfirmasi. Gunakan [kontrol profil](governance/CONTROL_PROFILES.md) dan [review katalog](governance/CONTROL_CATALOG_REVIEW.md).
6. Buka [indeks prompt](prompts/INDEX.md), pilih satu prompt untuk satu file template existing, dan berikan fakta serta sumber proyek. REVIEW menghasilkan usulan; EDIT mengubah target yang ditentukan. Jangan mengisi placeholder dengan asumsi yang belum diverifikasi.
7. Tetapkan penerimaan dan uji sebelum build. Telusuri PRD → Intent/Plan → task/MR → test → kandidat. Jalankan review kode, checks engineering dan suite yang berlaku; catat test yang tidak dijalankan beserta alasannya. [Standar engineering](governance/ENGINEERING_STANDARD.md)
8. Di G4, cocokkan bukti evaluasi, audit, UAT dan pemulihan dengan kandidat/scope yang ditinjau. Di G5, Business Owner, Lead dan release owner memeriksa nilai, risiko dan kesiapan operasi sesuai mandat. Catat keputusan di sumber resmi; **Hold** untuk bukti belum cukup dan **No-Go** untuk kegagalan kontrol wajib yang terverifikasi pada kandidat tersebut. [Checklist adopsi](governance/PROJECT_ADOPTION_CHECKLIST.md)
9. Jika disetujui, ukur outcome terhadap baseline dan tinjau ulang keputusan ketika perubahan material terjadi. Agent dapat merangkum status dan next action; approval tidak diwariskan ke kandidat atau scope baru tanpa pemeriksaan.

## Alur dan peran ringkas

| Gate | Pertanyaan | Bukti yang ditinjau | Keputusan |
| --- | --- | --- | --- |
| G1 Discovery | Masalah siapa, baseline dan hasil yang diinginkan apa? | Problem statement, PRD@revisi, scope dan sign-off sesuai SOP | Pemilik bisnis/IT sesuai SOP |
| G2 Design | Apa yang akan dibangun, risiko dan bagaimana mengukurnya? | Intent–Plan, arsitektur, profil, kriteria evaluasi, data dan batas aksi | Approval Intent serta permintaan planning/execute oleh pemegang mandat |
| G3 Build | Perubahan dan kandidat mana yang direview? | MR, hasil checks, sumber, konfigurasi dan identitas artefak | Reviewer dan Lead sesuai peran |
| G4 Evaluation | Apakah kandidat memenuhi kontrol dan kriteria? | Test, evaluasi, audit, UAT, smoke dan rehearsal pemulihan sesuai scope | QA/Lead dan reviewer domain; Business Owner untuk UAT sesuai scope |
| G5 Release | Apakah manfaat, kontrol dan operasi cukup untuk scope rilis? | G4 terkini, baseline/ROI, monitoring, on-call, fallback dan approval | Business Owner, Lead dan operator/release owner sesuai mandat |

Peran dalam tabel adalah panduan, bukan pengganti RACI, SOP atau delegasi resmi. Tahap yang relevan dan kedalaman bukti dapat berbeda untuk eksperimen offline, pilot dan layanan live.

## Contoh AI: pencarian panduan onboarding

Masalah hipotetis: engineer menghabiskan waktu mencari panduan. Tetapkan baseline waktu pencarian dan target bersama pemilik bisnis. Output yang mungkin dibuat adalah aplikasi pencarian atau chatbot; outcome adalah perubahan waktu dan kualitas penyelesaian tugas, bukan jumlah fitur yang dibuat.

Jika aplikasi memakai retrieval dan model, pertimbangkan PROF-RAG dan PROF-GEN serta suite inference/harness bila perilakunya ada. Pastikan akses sumber hingga jawaban, holdout berlabel, sitasi, cache dan fallback cocok dengan corpus dan pengguna proyek. Bila dapat memicu tindakan yang berdampak, nilai PROF-ACTION. Data sensitif dan UI dapat memicu profil lain. Pengguna, data, model, versi, ambang, biaya dan approval dalam [contoh onboarding](examples/SYNTHETIC_WALKTHROUGH.md) hanyalah sintetis.

Untuk mencoba satu suite tanpa jaringan, dari root repo:

```sh
demo_dir="$(mktemp -d)"
python3 tools/evaluation/rag/run.py --output "$demo_dir/rag-demo.json"
```

Gunakan [contoh suite proyek](examples/PROJECT_EVAL_OFFLINE.md) untuk RAG, inference, agentic, harness dan ML/DL. Fixture replay adalah latihan format dan aturan; untuk produk nyata, tim menyiapkan data uji yang diizinkan, adapter capture, baseline dan threshold yang disepakati.

## Batas komponen

| Komponen | Fungsi |
| --- | --- |
| SiPandu | Workflow, template/prompt, kontrol dan rujukan bukti; bukan sistem otoritatif approval. |
| Context Circuit | Record dan workflow Intent–Plan native. SiPandu menautkan versi dan keputusan yang relevan. |
| Agent-plugins | Kapabilitas dan scaffold teknis yang dipilih sesuai proyek; ketentuan proyek tetap direview. |
| Sicepat testing | Skill/workflow testing yang dikelola terpisah; hasilnya dapat dirujuk sebagai bukti. |
| SiProof | Contoh aplikasi pemantau testing yang pernah dipakai meninjau bukti PR, replay dan rollback; README snapshot menyatakan impact scan tidak memakai AI saat runtime. Keberadaan integrasi lain perlu dikonfirmasi dan bukti tersebut tidak otomatis menjadi bukti kualitas RAG. |

## Mengapa keputusan desain ini diambil

- **Generik dan per profil:** digunakan beragam proyek; risiko pemetaan yang keliru ditangani lewat review sumber dan pemilik domain.
- **Satu prompt per template:** perubahan mudah direview; konsistensi antarfile tetap perlu diperiksa.
- **Agent menantang dan merekomendasikan:** asumsi menjadi terlihat; keputusan tetap milik manusia berwenang.
- **Kandidat terikat dan bukti berurutan:** mengurangi risiko tes versi lain dipakai untuk release; hash lokal sendiri belum membuktikan provenance.
- **Bukti dan ROI bersama:** membedakan output produk dari outcome; ROI tidak menghapus kewajiban kontrol keamanan atau persetujuan.

Versi katalog kontrol masih provisional. Pemeriksaan kandidat dan approval terbaru hanya mendukung fixture sintetis; sumber approval, otoritas, provenance build/capture dan target nyata belum terintegrasi. Langkah dan kriteria penutupan tercatat di [rencana verifikasi](governance/VERIFICATION_ROADMAP.md).

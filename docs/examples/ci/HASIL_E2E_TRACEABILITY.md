# Hasil uji ulang onboarding dan traceability

Scope seluruhnya lokal dan sintetis. Source yang diuji adalah arsip bersih commit SiPandu `61d0af8939359158ba57a579e5018b01bef50708`, SHA-256 arsip `77fb69c3adb3efabda1fc6bf4138636010612fb6a71ba6ce7d0801f5669e1a6f`. Tidak ada perubahan ClickUp, deployment atau job GitLab resmi. Identitas dan approval fixture bukan persetujuan manusia.

## Alur yang dijalankan

| Gate | Hasil dan batas bukti |
| --- | --- |
| G1 | Preflight 15 bagian PRD contoh; SHA-256 PRD `76c02a26f8acb9128d1f0548b5355d393afa984ba1e446a4869615c2bc6c415b`. Registry dan sign-off live Not run. |
| G2 | Context Circuit fixture `2.6.0-sicepat.1`, Intent `i100` hash snapshot approved `79c2b8a92a479c8e5764c7cf8cd28a3375d486384b74e860dd7f189be9d2832e`, Plan `p1000` hash `2cdcb70dec5fdc51c072499836239c3fd396fe09af0f84378ed7de4cec4b5d7a`. Pemeriksaan fixture lulus. |
| G3 | Build Go A, config dan corpus dicocokkan byte-nya terhadap manifest lokal. Fingerprint kandidat gabungan `83333ec56df164f32d118f03db9cf714cab0cb6dca9883b138b5d1a148e2bed5`. |
| G4 | Suite replay RAG 53, inference 6 dan harness 9 kasus lulus; crosswalk dan adapter fixture siap direview. CI sintetis Pass. |
| G5 | Rekomendasi fixture Go pilot terbatas; simulasi A → B → A Pass → Fail → Pass, pulih sekitar 0,124 detik. Approval rilis nyata Not run. |

Crosswalk sintetis `020d24741112aa34525abc66b328da68d22963693b7b76ba2edf019162b39824` mengikat subject keputusan PRD, snapshot approved Intent dan Plan. Intent terkini berbeda secara byte karena metadata link Plan; validator membolehkan hanya penambahan spesifik itu. [Kontrak](TRACEABILITY_OFFLINE.md)

## Uji mismatch

| Kasus | Hasil |
| --- | --- |
| File, crosswalk, subject keputusan dan bukti fixture sesuai | Pass untuk review sintetis |
| Byte PRD, Intent approved, Intent terkini, atau Plan diubah tanpa memperbarui crosswalk | Hold |
| Subject keputusan PRD, Intent atau Plan berbeda | Hold |
| PRD, Intent atau Plan direvisi secara konsisten dan crosswalk dipin ulang, tetapi approval tetap untuk revisi sebelumnya | Trace siap direview; **approval Hold** |
| Intent terkini diubah di luar metadata link Plan, walau crosswalk dipin ulang | Hold |
| Crosswalk hilang | Hold |
| Kontrol wajib gagal pada kandidat terikat walau crosswalk hilang | No-Go |

Total 14 skenario onboarding sesuai ekspektasi. Dari arsip bersih, 202 tes dan 66 skenario job YAML lokal lulus; fixture HITL lintas testing 24/24. Satu tes regresi tambahan di working tree memeriksa revisi PRD/Intent/Plan yang konsisten tetapi masih memakai approval lama; seluruh 203 tes lulus. Artifact dan hash job diverifikasi **lokal**, tidak diunggah ke runner resmi.

## Gap sebelum runner resmi dan proyek nyata

1. Pipeline/runner resmi belum menjalankan versi ini. Tentukan fixture, runner, pin terproteksi, retensi dan cara memeriksa artifact; status job lokal bukan bukti GitLab.
2. Crosswalk, policy, snapshot sumber dan keputusan dibuat lokal. Belum terbukti bahwa Intent terkini, approval, identitas, mandat atau pencabutan berasal dari sumber resmi. Aturan pengecualian metadata Context Circuit masih perlu disetujui owner.
3. Build Go A adalah pencarian deterministik. Capture RAG/inference/harness adalah replay berlabel kandidat, belum terbukti hasil eksekusi binary atau layanan LLM. Provenance source/build/capture/target tetap klaim fixture.
4. Katalog profil masih provisional; baseline outcome/ROI, UAT, evaluasi data nyata, kesiapan operasi dan approval G4/G5 belum tersedia. Pass fixture bukan Go release nyata.

[Rencana verifikasi](../../governance/VERIFICATION_ROADMAP.md) · [Approval sintetis](APPROVAL_SOURCE_OFFLINE.md) · [Provenance sintetis](PROVENANCE_OFFLINE.md)

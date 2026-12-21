# Review fixture traceability dan bukti CI

Catatan ini membantu engineer membedakan hasil evaluasi sintetis dari bukti yang diperlukan untuk proyek nyata. Fixture bukan PRD resmi, approval manusia, hasil model terhadap data nyata, atau izin release.

## Apa yang diuji

Pada latihan lokal, 11 skenario menghasilkan verdict yang diharapkan: fixture konsisten Pass, versi model salah No-Go, perubahan byte PRD/Intent/Plan/Intent terkini Hold, approval atau mandat yang dicabut atau kedaluwarsa Hold, dan mismatch hash policy Hold. Hasil ini adalah replay fixture, bukan pengujian approval ke sumber organisasi.

Pada uji runner terpisah, seluruh 11 artifact diunduh dan diperiksa. Pass dan No-Go cocok dengan lokal; sembilan kasus Hold mencakup empat perubahan dokumen, dua perubahan status approval, dua perubahan mandat, dan mismatch policy. Masing-masing mencakup fixture sintetis, snapshot dan laporan; fingerprint, referensi crosswalk, hash tujuh laporan, laporan suite dan capture telah dicek. Pada run historis, empat mismatch dokumen tidak mencantumkan hash snapshot keputusan dan otoritas di `ci-review.json`. Perubahan berikutnya mencatat hash setiap snapshot lokal yang dapat dibaca dan di-parse secara terpisah dari status gate; hasilnya telah diverifikasi ulang pada runner. Hash ini tidak membuktikan approval. Status job gagal saja tidak membuktikan verdict Hold atau No-Go tanpa memeriksa laporannya.

Runner yang diamati menarik image menggunakan digest tetap. Uji awal memakai hash tetap dalam konfigurasi branch yang sama, sehingga hanya menguji mismatch secara fungsional. Uji ulang memakai protected branch dan protected project variables terpisah dari source fixture: seluruh 11 artifact menunjukkan 1 Pass, 1 No-Go dan 9 Hold sesuai skenario. Artifact memuat input dan laporan sintetis; pemeriksaan lokal mencocokkan commit, fingerprint, crosswalk, hash tujuh laporan dan suite, capture, serta mutasi yang dimaksud. Pada run berikutnya dengan perbaikan CI review, hash kedua snapshot cocok dengan bytes input pada seluruh 11 artifact, termasuk empat kasus perubahan dokumen. Safari mengekstrak unduhan otomatis; hash ZIP asli tidak tersedia.

## Checklist untuk proyek

- [ ] Tentukan pemilik pin dan reviewer yang berbeda dari pihak yang mengubah kandidat; gunakan sumber hash dan image yang dilindungi sesuai kebijakan CI. Periksa hak edit, proteksi branch dan urutan prioritas variabel CI. Protected branch dan variable pada platform yang sama hanya membentuk pemisahan tugas jika hak aksesnya benar-benar dipisahkan.
- [ ] Verifikasi digest image dan pin katalog, policy serta crosswalk yang sudah disetujui terhadap sumber tepercaya. Hash yang dihitung dari input yang sama pada job yang sama membuktikan konsistensi, bukan persetujuan independen.
- [ ] Uji Pass, Hold dan No-Go; secara terpisah uji perubahan dokumen yang telah di-approve, pencabutan dan masa berlaku approval/mandat, mismatch policy serta input yang hilang. Catat commit, runner, image, waktu, status job dan batas percobaan.
- [ ] Unduh artifact tiap job, periksa verdict dan alasan, fingerprint serta ikatan kandidat, hash laporan dan suite, dan isi input yang relevan. Catat file atau hash yang tidak tersedia; jangan menyimpulkan hasil dari warna pipeline saja.
- [ ] Tentukan input minimum, klasifikasi data, kontrol akses, retensi dan cara verifikasi ulang sebelum mengarsipkan bukti proyek nyata. Menyertakan seluruh input hanya sesuai untuk fixture sintetis ini.
- [ ] Tetapkan adapter sumber approval, identitas/mandat dan provenance nyata yang disetujui organisasi. **Hold** bila sumber, wewenang atau bukti yang diwajibkan tidak bisa dibuktikan; keputusan akhir dicatat pemilik keputusan.

Protected run menggunakan branch dengan push dan merge untuk Maintainers dan force push nonaktif. Pemisahan kewenangan pemilik pin dan pembuat perubahan belum dibuktikan; admin atau Maintainer yang berwenang mungkin dapat mengubah kedua sisi. Prioritas variable CI dan perlindungan perubahan tetap perlu ditinjau. Hash crosswalk masih dihitung dalam job yang sama, bukan pin persetujuan independen. Bukti teknis ini tidak menggantikan review G4 atau approval G5 manusia.

Rancangan sumber pin crosswalk dan pemisahan kewenangan tersedia di [kontrak verifikasi approval](../../governance/APPROVAL_VERIFICATION.md#rancangan-pin-crosswalk-dan-pemisahan-kewenangan).

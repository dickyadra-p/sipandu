# Review fixture traceability dan bukti CI

Catatan ini membantu engineer membedakan hasil evaluasi sintetis dari bukti yang diperlukan untuk proyek nyata. Fixture bukan PRD resmi, approval manusia, hasil model terhadap data nyata, atau izin release.

## Apa yang diuji

Pada latihan lokal, 11 skenario menghasilkan verdict yang diharapkan: fixture konsisten Pass, versi model salah No-Go, perubahan byte PRD/Intent/Plan/Intent terkini Hold, approval atau mandat yang dicabut atau kedaluwarsa Hold, dan mismatch hash policy Hold. Hasil ini adalah replay fixture, bukan pengujian approval ke sumber organisasi.

Pada uji runner terpisah, empat artifact sudah diunduh dan diperiksa: Pass, No-Go, perubahan PRD, dan perubahan Intent menghasilkan verdict yang sama dengan lokal. Masing-masing mencakup fixture sintetis, snapshot dan laporan; fingerprint, referensi crosswalk, hash tujuh laporan dan laporan suite telah dicek. Pada dua mismatch dokumen, hash snapshot keputusan dan otoritas tidak muncul dalam `ci-review.json`, sehingga tidak dapat dibandingkan dengan laporan itu walaupun file snapshot ada dalam artifact. Tujuh artifact skenario lainnya **belum diverifikasi**. Status job gagal saja tidak membuktikan verdict Hold atau No-Go tanpa memeriksa laporannya.

Runner yang diamati menarik image menggunakan digest tetap. Pengujian itu menggunakan nilai hash tetap di konfigurasi branch yang sama, sehingga memeriksa perbedaan hash secara fungsional tetapi **tidak membuktikan sumber pin independen**.

## Checklist untuk proyek

- [ ] Tentukan pemilik pin dan reviewer yang berbeda dari pihak yang mengubah kandidat; gunakan sumber hash dan image yang dilindungi sesuai kebijakan CI. Periksa hak edit, proteksi branch dan urutan prioritas variabel CI. Protected branch dan variable pada platform yang sama hanya membentuk pemisahan tugas jika hak aksesnya benar-benar dipisahkan.
- [ ] Verifikasi digest image dan pin katalog, policy serta crosswalk yang sudah disetujui terhadap sumber tepercaya. Hash yang dihitung dari input yang sama pada job yang sama membuktikan konsistensi, bukan persetujuan independen.
- [ ] Uji Pass, Hold dan No-Go; secara terpisah uji perubahan dokumen yang telah di-approve, pencabutan dan masa berlaku approval/mandat, mismatch policy serta input yang hilang. Catat commit, runner, image, waktu, status job dan batas percobaan.
- [ ] Unduh artifact tiap job, periksa verdict dan alasan, fingerprint serta ikatan kandidat, hash laporan dan suite, dan isi input yang relevan. Catat file atau hash yang tidak tersedia; jangan menyimpulkan hasil dari warna pipeline saja.
- [ ] Tentukan input minimum, klasifikasi data, kontrol akses, retensi dan cara verifikasi ulang sebelum mengarsipkan bukti proyek nyata. Menyertakan seluruh input hanya sesuai untuk fixture sintetis ini.
- [ ] Tetapkan adapter sumber approval, identitas/mandat dan provenance nyata yang disetujui organisasi. **Hold** bila sumber, wewenang atau bukti yang diwajibkan tidak bisa dibuktikan; keputusan akhir dicatat pemilik keputusan.

Protected-run fixture dan verifikasi seluruh artifact runner belum selesai. Bukti teknis ini tidak menggantikan review G4 atau approval G5 manusia.

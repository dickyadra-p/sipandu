# Provenance kandidat · latihan sintetis offline

Validator `provenance.py` memeriksa konsistensi empat receipt **yang disuplai sebagai data fixture**. Ini adalah kontrak latihan dan pemeriksaan rantai, bukan attestation tepercaya, verifikasi identitas, bukti bahwa source membangun binary, bukti capture benar-benar dihasilkan binary, atau pengamatan deployment nyata. `actual_provenance_verification` selalu `Not run`.

| Mata rantai | Yang diperiksa pada fixture |
| --- | --- |
| Source | Commit cocok dengan input independen CI; hash file snapshot lokal cocok dengan receipt source dan klaim build. File snapshot sintetis tidak dibuktikan sebagai isi commit Git. |
| Build | Identitas builder dan build ID fixture, source, hash artefak dan seluruh hash material cocok dengan binding kandidat. Byte komponen diperiksa oleh validator binding. |
| Capture | Runner fixture, build ID, hash artefak, fingerprint kandidat dan hash setiap capture cocok dengan binding dan suite yang dipilih. Ini tidak membuktikan capture berasal dari eksekusi artefak. |
| Target | Identitas observer fixture, target project/environment/scope/revision, build ID, artefak, material dan kandidat cocok. Ini adalah klaim pengamatan sintetis, bukan observasi container atau Kubernetes. |

Semua receipt harus `current`, belum expired, dalam batas umur policy dan berurutan source → build → capture → target. Identitas harus cocok dengan [policy sintetis](../../../tools/evaluation/provenance_policy.synthetic.json) yang hash-nya diberikan terpisah. Policy, receipt dan identitas tersebut adalah contoh yang dapat dipalsukan; pin lokal hanya mendeteksi perbedaan terhadap nilai input, tidak menciptakan trust boundary.

## Menjalankan

Ikuti [latihan binding kandidat](../CANDIDATE_BINDING_OFFLINE.md); generator `synthetic_provenance.py` menyiapkan `provenance.json` dan `source-snapshot.synthetic.txt` untuk fixture binding, lalu `ci_review.py` menerima packet dan hash policy. Gunakan direktori output baru. Jangan gunakan generator atau identitas fixture untuk membuat bukti live.

Job mengarsipkan `provenance-review.json` dan mencatat hash packet, policy dan report di `ci-review.json`. Packet mentah tidak termasuk daftar artifact default. Rantai tidak cocok/hilang → Hold. Kegagalan suite yang berkaitan dengan binding **dan rantai sintetis lengkap** → No-Go sintetis; jika rantai tidak cocok, gagal tidak diatribusikan ke kandidat dan verdict Hold. Approval aktual tetap Not run.

## Uji lokal dan batas adopsi

Verifier YAML lokal mencakup mismatch atau kehilangan source, build, capture, target, policy, receipt usang serta kontrol gagal dengan provenance tidak cocok. Unit test menambah modifikasi byte source, identitas fixture salah, material berbeda, revoked dan urutan waktu salah. Semua pengamatan dilakukan dengan fixture yang dihasilkan lokal; Pass hanya berarti struktur dan hubungan fixture konsisten.

Sebelum keputusan nyata, platform dan pemilik proyek harus menyepakati serta menguji sumber commit/build, identitas builder, attestation, integritas capture, pengamatan target, aturan freshness/revocation dan konfigurasi policy terlindungi melalui jalur yang benar-benar independen. Bukti, kewenangan, protection rules dan kemampuan API belum diverifikasi di sini. [Rencana verifikasi](../../governance/VERIFICATION_ROADMAP.md).

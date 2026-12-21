# Review approval manusia dan applicability

Ini kontrak review generik, bukan adapter ke sistem resmi atau daftar RACI SiCepat. Sumber resmi proyek (misalnya record PRD sesuai SOP, Intent–Plan native, MR atau sistem persetujuan yang berlaku) tetap pemilik keputusan. Identitas atau `Approved` pada file input belum membuktikan identitas, otoritas maupun keputusan yang masih berlaku.

## Urutan review

1. Tentukan keputusan, gate, scope, environment, fingerprint atau revisi material, serta keputusan pendahulu yang relevan. Gunakan [Integrasi](INTEGRATION.md) untuk membedakan sign-off PRD, approval Intent, permintaan planning dan permintaan execute. Tentukan siapa pemegang mandat berdasarkan RACI atau delegasi **yang bisa diverifikasi**. Jika belum ditetapkan, catat TBD dan Hold pada gate terkait.
2. Agent menyajikan usulan, alasan, bukti yang dapat diperiksa, batas, risiko dan alternatif. Untuk N/A, jelaskan mengapa check kondisional tidak terpicu, konsekuensi jika salah, dan pemicu review ulang. Kontrol minimum tidak bisa dinyatakan N/A. Jika sumber tidak tersedia atau bertentangan, jangan mengubahnya menjadi persetujuan.
3. Pemegang mandat meninjau dan menyatakan keputusan dalam sumber resmi. Verifikator manusia yang ditunjuk proyek memeriksa sumber, identitas serta wewenang, keputusan eksplisit, waktu/window, state saat ini, source revision dan kecocokan target. Reviewer domain, Data Owner atau Security ikut sesuai pemicu dan kebijakan. Jangan menyimpulkan kewenangan dari nama peran pada JSON, ID record, atau hasil CI.
4. Catat rujukan yang boleh dibagikan di [Approval Log](APPROVALS.md), tanpa token atau data mentah. Ikat acceptance pada scope, fingerprint, mode, pihak yang memeriksa, waktu pemeriksaan dan hasil sumber. Sumber synthetic hanya dapat menopang latihan synthetic. Jika verifikasi gagal atau tidak tersedia, `Pending/Blocked` dan rekomendasi Hold; jika kontrol wajib terverifikasi gagal pada kandidat, No-Go tetap didahulukan.
5. Periksa ulang sebelum gate dan setelah perubahan material: data, fitur, role, konfigurasi, model, prompt, corpus, policy, target, RACI atau pencabutan. Tandai record lama revoked/superseded sesuai sumber; minta penilaian dan keputusan baru. Jangan memakai waktu kedaluwarsa fixture sebagai kebijakan default.

## Integrasi adapter

Adapter masa depan dapat membaca sumber resmi dengan hak minimum, tetapi harus memverifikasi provenance dan identitas, menangani pagination/rate limit, kegagalan atau hasil ambigu secara fail-closed, dan tidak menulis keputusan tanpa otorisasi. Pisahkan kesalahan teknis dari keputusan penolakan. Rekam versi adapter, query/scope tersanitasi, waktu dan referensi immutable; hindari memasukkan credential atau isi sensitif pada artifact CI. Perlindungan sumber inventory dan penentuan kewenangan dilakukan oleh sistem resmi, bukan oleh nilai yang disuplai job.

`ci_review.py` saat ini memeriksa struktur dan mengharuskan inventory; ia **belum** mengakses sumber resmi dan mode offline replay tetap Hold. Jangan menganggap job hijau fixture sebagai persetujuan produksi.

## Rancangan kontrak adapter sumber resmi

Adapter belum terhubung ke ClickUp, Context Circuit, GitLab atau sumber organisasi lain. Jangan mengasumsikan endpoint atau struktur field di bawah telah tersedia; owner masing-masing sistem harus mengonfirmasi kontrak dan aksesnya.

| Tahap | Kontrak yang diusulkan | Jika tidak dapat diverifikasi |
| --- | --- | --- |
| Request | Keputusan/gate, source ID dan revisi, target/scope/fingerprint, peran yang memiliki mandat, rentang waktu dan versi kebijakan. Ambil target serta policy dari sumber konfigurasi terlindungi. | Hold |
| Fetch read-only | Adapter memakai identitas layanan berizin minimum, koneksi tervalidasi, pagination dan retry terbatas. Ambil event terbaru termasuk pencabutan/supersession; simpan timestamp, versi adapter dan source reference yang aman. | Hold; catat error terpisah dari penolakan manusia |
| Verifikasi identitas dan mandat | Cocokkan identitas actor dan peran dengan roster/delegasi resmi pada waktu dan scope keputusan. Payload yang menyatakan dirinya `human`, `Approved`, atau `verified_authority` bukan bukti. | Hold |
| Verifikasi keputusan | Cocokkan status current, source dan revisi, target, kandidat, scope, expiry/window, urutan Intent approval → planning request → execute request, serta perubahan material. | Hold atau eskalasi; kontrol wajib yang terverifikasi gagal pada kandidat yang terikat menghasilkan No-Go |
| Handoff | Keluarkan hasil dan rujukan tersanitasi untuk reviewer manusia; reviewer tetap mencatat keputusan di sistem resmi. Jangan menulis/menyetujui via adapter tanpa instruksi dan izin yang sesuai. | Hold |

Rancangan harus diuji terhadap unreachable, timeout, paginasi parsial, role yang dicabut, keputusan revoked/superseded, target berbeda, snapshot usang, waktu tidak valid dan konflik event. [Fixture adapter sintetis](../../tools/evaluation/approval_adapter_fixture.py) dan test-nya memodelkan sebagian kondisi ini dengan data lokal. Boolean dalam fixture **bukan** verifikasi identitas; modul menolak mode live dan tidak dihubungkan sebagai approval CI.

Implementasi tambahan [`approval_source.py`](../../tools/evaluation/approval_source.py) memeriksa snapshot keputusan serta snapshot identitas/mandat terpisah **hanya dalam mode sintetis** dan terhubung ke CI latihan. Ini berbeda dari mock boolean di atas. Sumber, roster, policy dan perannya masih dibuat sendiri oleh fixture; hasilnya bukan verifikasi sumber resmi. [Kontrak, cara mencoba, dan gap](../examples/ci/APPROVAL_SOURCE_OFFLINE.md).

### Pemetaan sumber yang harus dikonfirmasi

- **G1 PRD:** PM/owner menautkan versi PRD dan sign-off bisnis/IT ke sumber yang ditetapkan SOP SiCepat. Pemeriksaan Registry hanya dilakukan dengan akses dan izin yang berlaku. Adapter harus mengonfirmasi bahwa record memang untuk Doc/Registry dan revisi yang sama.
- **G2 Intent–Plan:** baca Intent/Plan native Context Circuit dan sumber keputusan manusia yang relevan. Tiga fakta—approval Intent, permintaan planning dan permintaan execute—harus memiliki referensi dan urutan masing-masing. Keberadaan Plan atau hasil `check` tidak membuktikan ketiganya.
- **G4/G5:** identitas reviewer domain, Business Owner, Lead dan operator serta referensi keputusan dipetakan melalui RACI/delegasi proyek dan sumber organisasi yang disepakati. Cocokkan dengan scope, window, target dan fingerprint. Belum ditetapkan satu API universal untuk semua keputusan tersebut.

Contoh request teredaksi memuat `decision_key`, `source_id@revision`, `target`, `allowed_role_policy_ref`, `max_snapshot_age` dan `mode`. Response adapter yang diusulkan memuat status fetch, `source_ref@revision`, actor identifier, role/delegation evidence reference, decision/status, target, observed/fetched/expiry timestamps, revocation/supersession dan reviewer. Kunci dan skema ini adalah rancangan, bukan klaim field resmi SiCepat. Kredensial tidak masuk JSON atau artifact.

### Latihan mock dan batasnya

```sh
python3 -m unittest discover -s tools/evaluation -p 'test_approval_adapter_fixture.py' -v
```

Fixture menguji keputusan sesuai scope, sumber tidak tersedia, mismatch, actor bukan manusia, role tidak sesuai, snapshot usang, revoked dan mode live. Hasil positif hanya `Ready for human review` dengan `actual_approval: Not run`. Fixture tidak menghubungkan atau mengotorisasi sumber resmi; verifikasi integrasi sesungguhnya harus disepakati dan diuji bersama owner sistem.

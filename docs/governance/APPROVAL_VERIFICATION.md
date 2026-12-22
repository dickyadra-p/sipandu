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

## Rancangan pin crosswalk dan pemisahan kewenangan

Rancangan ini belum terintegrasi ke adapter live dan bukan bukti approval resmi. Untuk release nyata, pemilik governance, pemilik proyek, dan pengelola CI harus menyepakati sumber serta perannya sesuai kebijakan organisasi.

1. **Bekukan kandidat dan dokumen.** Kaitkan source commit, digest artifact dan konfigurasi, PRD@hash, Intent@ID/hash, Plan@ID/hash, dan target deployment. Bentuk crosswalk sebagai artifact terpisah setelah kandidat dibangun agar tidak ada siklus hash terhadap commit fixture yang membentuk dirinya sendiri.
2. **Review dan otorisasi.** Pemilik keputusan yang berwenang meninjau isi serta target crosswalk dan mencatat keputusannya pada sumber keputusan resmi. Decision record harus merujuk hash crosswalk, identitas, mandat, waktu, masa berlaku dan status pencabutan. Agen hanya mengusulkan; hash tidak membuktikan adanya approval.
3. **Publikasi pin independen.** Pengelola yang berwenang menerbitkan digest crosswalk dan versi policy melalui sumber tepercaya yang dilindungi dari perubahan pipeline kandidat, dengan jejak audit dan kontrol perubahan. Pada tim kecil orang dapat merangkap peran; gunakan review orang lain atau kontrol kompensasi yang disetujui pemilik risiko sesuai dampak proyek. Sumber dapat berupa registry keputusan atau konfigurasi CI organisasi yang menyediakan pembatasan akses dan provenance; protected variable saja belum membuktikan pemisahan kewenangan.
4. **Verifikasi sebelum gate.** Runner yang dapat dipercaya membaca pin dari sumber tersebut dan menghitung hash bytes crosswalk yang digunakan. Periksa kesesuaian kandidat/target/dokumen dan keputusan resmi, mandat, freshness dan revocation. Pin tidak boleh berasal dari file yang baru dibuat job yang sedang dievaluasi. Hilang, mismatch, kedaluwarsa, pencabutan, atau sumber tidak dapat diverifikasi menghasilkan Hold; tidak boleh fallback ke pin yang diklaim kandidat.
5. **Catat bukti minimum.** Simpan digest yang diharapkan dan aktual, identitas dan revisi sumber pin, referensi keputusan dan mandat, versi policy, commit/digest kandidat, target, waktu, identitas runner dan hasil verifikasi; batasi akses dan retensi sesuai klasifikasi data. Hash menunjukkan byte yang dibaca, bukan validitas semantik atau otorisasi manusia.

Periksa aturan prioritas variabel CI, siapa yang bisa mengubah protected ref, pipeline konfigurasi dan sumber pin, serta apakah orang yang sama dapat mengubah semuanya. Kelayakan rancangan bergantung pada verifikasi pemisahan peran dan sumber resmi; bila belum terbukti, pertahankan Hold untuk keputusan nyata. Untuk fixture sintetis, gunakan sumber pin uji terpisah dan tandai jelas bahwa ia tidak menguji kewenangan manusia atau rantai provenance produksi.

Implementasi latihan `tools/evaluation/pin_registry.py` memeriksa snapshot registry sintetis terhadap digest yang dipasok secara terpisah dan memeriksa kandidat, target, waktu, status, serta klaim tiga peran. Perangkapan peran memerlukan kontrol kompensasi dan konfirmasi HITL sintetis yang valid. Kontrol registry ini selalu wajib untuk CI review; flag lama `--require-pin-registry` tetap diterima untuk kompatibilitas tetapi tidak mengubah kebijakan. Peran, mandat, dan approval dalam snapshot adalah klaim fixture: pemisahan hak teknis yang nyata harus dibuktikan melalui pengelolaan sumber pin, hak akses dan audit yang independen dari kandidat.

### Review akses dan audit pada fixture GitLab

Pada review fixture, daftar anggota yang terlihat hanya satu Owner; branch fixture memperbolehkan Maintainer push dan merge serta melarang force push. Ini belum menunjukkan pemisahan pengelola pin, pengubah kode CI, dan reviewer. Karena pengelola protected variable atau CI yang berwenang dapat mempengaruhi hasil, `protected` dan tiga identitas yang diklaim di JSON tidak cukup sebagai bukti *separation of duties*. Tidak boleh mengasumsikan bahwa anggota langsung merupakan seluruh akses efektif: audit juga harus mencakup hak turunan, group sharing, service account, access token, administrator instance, akses runner, pengubah branch dan policy, serta akses ke sumber pin di luar GitLab.

Pada fixture yang sama, pengaturan pipeline variables terlihat `No one allowed` setelah reload dan sesi browser dapat melakukan GET API sebagai Owner. Endpoint audit project mengembalikan `404 Not Found`; penyebabnya belum diketahui. Halaman Activity memperlihatkan push, tetapi bukan bukti cakupan audit perubahan variable, hak akses, atau kebijakan. Tidak ada bukti retensi, ketidakberubahan, export atau monitoring audit event. Perlu pemeriksaan owner GitLab terhadap tier, versi, otorisasi dan konfigurasi audit/streaming; jangan menyimpulkan bahwa tidak ada perubahan hanya dari 404 atau daftar kosong.

Sebelum trust root digunakan pada proyek nyata, owner governance dan GitLab perlu membuktikan hal berikut untuk scope masing-masing proyek:

| Pemeriksaan | Bukti yang diperlukan | Keputusan jika belum ada |
| --- | --- | --- |
| Akses efektif dan pemisahan peran | Roster bertanggal untuk penulis kandidat, pengelola branch/CI, penerbit dan reviewer pin, administrator GitLab, serta akses turunan dan mesin; identitas dan mandat dicek di sumber resmi. | Hold; ajukan kontrol kompensasi untuk dinilai dan disetujui pemilik risiko, bukan otomatis lulus. |
| Sumber pin | Bukti job kandidat tidak dapat mengubah sumber atau policy, histori versi dan akses, serta review orang lain atau kontrol kompensasi sesuai risiko yang disetujui pemilik keputusan. | Hold; protected variable di project yang sama bukan bukti independensi. |
| Audit | Event relevan untuk pembuatan/perubahan/penghapusan variable, akses/perubahan keanggotaan, branch protection, konfigurasi pipeline dan sumber pin; uji penerimaan event dengan perubahan fixture yang disetujui dan aman. Simpan referensi actor, waktu, target dan versi, tanpa nilai rahasia. | Hold sampai cakupan, retensi, perlindungan, reviewer dan tindak lanjut diuji. |
| Hak istimewa darurat | Prosedur break-glass, batas masa berlaku, pencatatan alasan dan review independen sesudahnya. | Hold atau eskalasi ke pemilik risiko. |

Dokumentasi GitLab menjelaskan bahwa pipeline variables memiliki prioritas tinggi, pengaturan pembatasan tidak mencakup project/group variables dan kebanyakan variabel YAML, serta audit event dan streaming bergantung pada tier/versi dan konfigurasi. Contoh event yang perlu dicocokkan dengan versi instance antara lain `ci_variable_created`, `ci_variable_updated`, dan `ci_variable_deleted`; bukti penyimpanan dan kedatangan event tetap harus diuji pada instance sendiri. Lihat [CI/CD variables](https://docs.gitlab.com/ci/variables/) dan [audit event types](https://docs.gitlab.com/user/compliance/audit_event_types/).

### Penyesuaian untuk tim kecil

Peran Developer, Maintainer, penulis kandidat, pengelola pin, dan reviewer adalah **tanggung jawab**, bukan syarat satu orang untuk setiap peran. Dua AI Engineer dapat merangkap tanggung jawab dan bergantian mengerjakan atau mereview sesuai ketersediaan dan profil risiko. Agent dapat membantu menyiapkan perubahan, mengidentifikasi konflik kepentingan dan menyarankan kontrol; keputusan dan penerimaan risiko tetap dicatat oleh manusia yang berwenang.

Untuk setiap proyek, catat siapa yang menyiapkan dan memeriksa perubahan, bukti yang ditinjau, dan siapa yang menyetujui keputusan. Jika tidak ada reviewer yang berbeda, catat keterbatasan, kontrol kompensasi yang tersedia, alasan kecukupan dan keputusan pemilik risiko; jangan menyebutnya review independen. Pada perubahan atau dampak yang memerlukan independensi menurut kebijakan yang berlaku, eskalasi ke pemilik keputusan yang berwenang; ketiadaannya berarti Hold. Tidak ada kewajiban mengadakan pengujian API lintas tiga role untuk setiap proyek.

**Implementasi fixture:** validator menerima perangkapan dengan minimal dua identitas manusia sintetis pada actor dan konfirmasi, alasan dan kontrol yang tidak kosong, file bukti lokal dengan SHA-256 yang cocok, serta konfirmasi pemilik risiko sintetis yang aktif, punya mandat berlaku, belum dicabut dan belum kedaluwarsa. Scope target, fingerprint dan crosswalk harus cocok. Konfirmasi mengikat hash isi kontrol kompensasi; perubahan alasan, kontrol atau rujukan bukti setelah konfirmasi menghasilkan Hold. Lihat [latihan registry](../examples/ci/TRACEABILITY_OFFLINE.md#kompensasi-untuk-tim-dua-orang) untuk kontrak dan uji.

Jalur ini hanya memeriksa konsistensi fixture; ia tidak menilai kecukupan kontrol, memverifikasi identitas/mandat atau mencatat persetujuan pada sumber resmi. `actual_approval` tetap `Not run`. Jika kebijakan proyek mensyaratkan independensi yang belum terbukti, keputusan nyata tetap Hold sampai pemilik keputusan menyelesaikannya. Jangan mengganti klaim fixture dengan identitas palsu atau menganggap hasil CI sebagai approval manusia.

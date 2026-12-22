# Traceability PRD → Intent–Plan · fixture sintetis

Adapter approval CI memerlukan crosswalk dan hash crosswalk yang diberikan terpisah. Pemeriksaan ini mengikat **byte yang diperiksa** ke subject keputusan fixture:

1. Hash PRD cocok dengan file lokal dan dengan marker `PRD-SHA256` pada snapshot Intent yang disetujui.
2. ID dan hash snapshot Intent cocok dengan subject approval Intent dan permintaan planning. ID dan hash Plan cocok dengan subject permintaan execute. Frontmatter Plan menunjuk ID Intent, dan marker `Intent-SHA256` menunjuk snapshot Intent yang disetujui.
3. Intent saat ini harus cocok dengan snapshot yang disetujui, kecuali tepat satu penambahan metadata `plans:` yang menunjuk Plan yang sama pada fixture Context Circuit. Perubahan konten, ID atau metadata lain menghasilkan Hold. Policy nyata untuk perubahan metadata memerlukan review owner Context Circuit.
4. Crosswalk membawa target dan fingerprint kandidat yang sama; perubahan byte, keputusan, crosswalk, target atau pin yang tidak cocok menghasilkan Hold. Kegagalan kontrol wajib yang telah terikat dan memiliki provenance fixture lengkap tetap No-Go meskipun crosswalk hilang.

## Menggunakan contoh

[Latihan binding](../CANDIDATE_BINDING_OFFLINE.md) menghasilkan crosswalk sederhana secara otomatis melalui `synthetic_approval_source.py`. Ia menampilkan path dan SHA-256 crosswalk, yang harus dipasok terpisah kepada `ci_review.py`. Contoh itu hanya memakai tiga file placeholder sintetis.

Untuk mengikat ke hasil [dry run onboarding](../DRY_RUN_OFFLINE.md), siapkan fixture binding kandidat dan salin file berikut **ke dalam root fixture**: `docs/examples/ONBOARDING_PRD.md`, `evidence/G2-intent-approved.md`, `evidence/G2-intent.md`, dan `evidence/G2-plan.md`. `G2-intent-approved.md` adalah snapshot setelah approval fixture; file Intent saat ini mungkin berbeda karena Context Circuit menambahkan link Plan.

```sh
# Sesuaikan path ke salinan fixture lokal yang sudah ada.
python3 tools/evaluation/synthetic_traceability.py --root . \
  --binding out/fixture/binding.json --output out/fixture/traceability.json \
  --prd out/fixture/prd.md --intent out/fixture/intent-approved.md \
  --current-intent out/fixture/intent-current.md --plan out/fixture/plan.md \
  --intent-id i100 --plan-id p1000
```

Lalu berikan file itu dan hash yang dipin kepada `synthetic_approval_source.py` melalui `--traceability` dan `--expected-traceability-sha256`, serta kepada `ci_review.py` melalui opsi yang sama. **Jangan** membuat ulang pin dari input yang belum direview pada jalur nyata. `traceability-review.json` dan hash-nya disimpan sebagai artifact CI fixture.

## Hasil onboarding sintetis

Uji dari ZIP bersih memakai PRD contoh dan record Context Circuit fixture yang benar-benar dibuat pada dry run: PRD `76c02a26f8acb9128d1f0548b5355d393afa984ba1e446a4869615c2bc6c415b`, snapshot approved Intent `i100` `a05b4c7c660e3ba42d2fdc7b37fc401aba2bc4e787563fee10568c55b9a12b23`, dan Plan `p1000` `bac51984200cfd7975524e21b6f729d8b080d2bb71bb17b566b08a307ee1a435`. Intent terkini memiliki hash berbeda karena link Plan fixture; perbedaan selain metadata link tersebut ditahan.

| Kasus | Verdict CI sintetis |
| --- | --- |
| File, crosswalk dan keputusan fixture cocok | Pass untuk review; approval aktual Not run |
| Byte PRD, snapshot Intent, Intent terkini atau Plan diubah | Hold |
| Subject keputusan PRD, Intent atau Plan berbeda | Hold |
| Crosswalk hilang | Hold |
| Kontrol wajib gagal pada kandidat terikat, crosswalk hilang | No-Go |

Regresi salinan bersih: 202 tes tools/evaluation/lima suite, 66 skenario job YAML lokal dan 24 fixture HITL lintas testing sesuai ekspektasi. Tidak ada job GitLab resmi baru, perubahan ClickUp atau deployment. Hash dan ID di atas hanya mengidentifikasi satu run sintetis.

## Batas

Pemeriksaan ini membuktikan kecocokan isi file dan klaim keputusan pada fixture, bukan keaslian snapshot approval, otoritas manusia, atau bahwa file `current_intent` benar-benar record terkini dari sumber resmi. Konfigurasi target/hash, snapshot, decision source dan provenance fixture dapat dibuat oleh pihak yang sama. Integrasi live perlu membaca versi resmi dan keputusan dari sumber yang berwenang, melindungi pin secara independen, menangani pembatalan/perubahan dan menentukan aturan metadata. Mode live tetap belum terintegrasi; approval aktual Not run. [Kontrak approval](APPROVAL_SOURCE_OFFLINE.md) · [Provenance](PROVENANCE_OFFLINE.md).

## Registry pin sintetis terpisah

Runner mewajibkan `SCAFFOLD_PIN_REGISTRY` (path snapshot lokal) dan `SCAFFOLD_PIN_REGISTRY_SHA256` (digest snapshot dari konfigurasi tepercaya yang terpisah). Sumber pin hilang, hash salah, perangkapan peran tanpa kompensasi dan konfirmasi fixture yang valid, mandat dicabut/kedaluwarsa, atau target/kandidat tidak cocok menyebabkan Hold. Hash crosswalk yang dipakai validator diambil dari registry, bukan dari opsi hash crosswalk yang diberikan kandidat. Tidak ada mode lulus tanpa registry: `SCAFFOLD_REQUIRE_PIN_REGISTRY=0` tidak menonaktifkan pemeriksaan.

Jalankan latihan sintetis lokal dengan `python3 -B tools/evaluation/verify_independent_pin_local.py --output /tmp/sipandu-pin-review` (direktori output harus belum ada). Latihan mencakup Pass, No-Go, pin hilang/salah, aktor yang sama, pencabutan mandat dan crosswalk berubah. Registry dan identitas di latihan adalah klaim fixture, tidak memverifikasi manusia atau kewenangan resmi. Untuk proyek nyata, terapkan sumber resmi, pin yang dikontrol terpisah dan pemisahan akses sebagaimana [rancangan kewenangan](../../governance/APPROVAL_VERIFICATION.md#rancangan-pin-crosswalk-dan-pemisahan-kewenangan).

Pada uji runner resmi fixture, tujuh artifact diperiksa: Pass dan No-Go sesuai skenario; pin hilang, pin salah, identitas penulis dan penerbit sama, crosswalk diubah, dan isi PRD diubah menghasilkan Hold. Pada kasus identitas sama, hash registry cocok dengan pin skenario negatif sehingga Hold berasal dari pemeriksaan klaim peran. Digest pin uji tersimpan pada protected project variable; siapa yang dapat mengubah variable dan branch serta kontrol review atau kompensasinya perlu dinilai. Pada proyek fixture, minimum role untuk pipeline variables diubah dari Developer menjadi **No one allowed** dan diverifikasi tersimpan. Ini tidak membatasi perubahan konfigurasi CI atau protected project variables oleh pengelola yang berwenang; pemisahan kewenangan dan audit tetap diperlukan. Setiap proyek yang mengadopsi harus memverifikasi kebijakan variabel serta precedence-nya sendiri. Kandidat dan seluruh klaim tetap sintetis.

Template CI umum tetap mengikat kandidat ke `CI_COMMIT_SHA`. Fixture runner khusus menggunakan kandidat sintetis yang dibekukan sebelum commit harness agar pin uji dapat disediakan terpisah tanpa siklus hash; pengecualian fixture itu bukan bukti bahwa build atau target nyata berasal dari kandidat tersebut. Untuk proyek nyata, gunakan receipt build/capture/target dari sumber yang berwenang dan jangan mengganti pengikatan commit hanya untuk membuat pin cocok.

## Regresi enforcement terbaru

Runner CI review selalu memeriksa registry; menghilangkan registry atau memasang `SCAFFOLD_REQUIRE_PIN_REGISTRY=0` tidak menghasilkan Pass. Regresi lokal terdiri dari 75 unit test dan 67 skenario job sintetis termasuk Pass, Hold, No-Go, serta percobaan mode off. Pipeline fixture terlindungi terbaru menjalankan delapan skenario: satu Pass, satu No-Go, dan enam Hold sesuai ekspektasi. Pada kasus mode off, registry kosong tetap Hold; hash registry yang salah dan klaim peran yang sama juga Hold. Delapan artifact diperiksa: fingerprint kandidat dan hash delapan laporan, sumber keputusan/otoritas/provenance, capture, serta laporan suite cocok dengan record masing-masing. Pada crosswalk yang diubah, hash aktual berbeda dari hash yang dipin. Pipeline berstatus failed karena skenario negatif memang keluar dengan kode 2 atau 3. Fixture, identitas, approval, dan provenance tetap sintetis.

Pengaturan **No one allowed** telah diverifikasi setelah reload; formulir pipeline manual tidak menampilkan input pipeline variables. Penolakan override melalui API/server dengan kredensial dan peran berbeda belum diuji, demikian pula pengelolaan protected variables oleh pihak yang independen. Hasil ini tidak membuktikan bahwa semua jenis variabel atau perubahan konfigurasi GitLab tidak dapat menimpa pin.

### Rencana uji API lintas peran — ditunda

Uji tiga role ini ditunda sesuai keputusan adopsi tim kecil dan bukan prasyarat universal bagi proyek. Pertahankan rincian ini sebagai referensi bila kelak diperlukan oleh profil risiko atau kebijakan. Pada review fixture, sesi browser terautentikasi dapat membaca API sebagai Owner, sedangkan akses API terminal tanpa kredensial mendapat `401`. Belum tersedia kredensial API terpisah dan anggota fixture untuk Maintainer serta Developer; hasil uji penolakan API lintas peran karenanya **Blocked**, bukan Pass. Jangan menyalin cookie browser atau membuat kredensial/menambah anggota tanpa proses akses yang berlaku. Project audit API juga menjawab `404`; ketersediaan audit dan penyebabnya belum diverifikasi.

Uji berikut hanya boleh dilakukan pada proyek fixture non-produksi yang job-nya telah diperiksa tidak melakukan deploy atau efek samping bisnis. Pemilik GitLab menyediakan identitas uji yang sah dan izin minimum; operator memastikan role efektif melalui sumber resmi, branch terlindungi, pengaturan `no_one_allowed`, endpoint API dan versi instance. Token tidak masuk dokumen, log, artifact, URL atau repo. Gunakan nilai override sintetis yang bukan secret.

| Identitas terverifikasi | POST tanpa pipeline variables | POST dengan pipeline variable sintetis yang mencoba override pin | Bukti minimum |
| --- | --- | --- | --- |
| Owner | Pipeline kontrol diterima dan ref/commit benar | Ditolak karena kebijakan pipeline variables | Status HTTP, pesan tersanitasi, request ID, waktu, role/identitas tersanitasi dan bukti kebijakan |
| Maintainer | Pipeline kontrol diterima jika diberi akses menjalankan ref | Ditolak karena kebijakan pipeline variables | Sama; bukti role efektif dan hak menjalankan ref |
| Developer | Pipeline kontrol diterima jika diberi akses menjalankan ref | Ditolak karena kebijakan pipeline variables | Sama; bukti role efektif dan hak menjalankan ref |

Untuk masing-masing identitas, konfirmasi terlebih dahulu identitas, akses project dan kontrol tanpa variabel. Penolakan karena token tidak valid, izin proyek/ref tidak cukup, branch tidak ada, body salah, jaringan atau rate limit adalah **Blocked/inconclusive**, bukan bukti enforcement. Ulangi dengan nama pin sintetis dan nilai berbeda; periksa respons penolakan spesifik serta bahwa tidak ada pipeline untuk permintaan negatif. Jika POST override diterima, catat **Fail**, amankan fixture dan investigasi sebelum pemakaian nyata. Jika pipeline kontrol dibuat, catat pipeline ID dan pastikan pipeline bersifat sintetis. Uji scheduled/trigger/downstream yang relevan secara terpisah karena aturan dan jalur identitas dapat berbeda; jangan menggeneralisasi hasil endpoint pipelines ke seluruh mekanisme GitLab.

## Kompensasi untuk tim dua orang

Registry sintetis tetap memiliki tiga kunci peran `candidate_author`, `pin_publisher`, dan `pin_reviewer`, tetapi ID-nya boleh berulang. Jika berulang, tambahkan `compensation`: `reason`, `control`, `target`, `candidate_fingerprint`, `crosswalk_sha256`, serta `evidence` berisi `path` relatif root dan `sha256` file yang tidak kosong. Tambahkan `confirmation` dengan actor fixture `risk_owner` aktif dan mandat target yang berlaku, status `Accepted`, state `current`, target, fingerprint, hash crosswalk, `confirmed_at`, `expires_at`, dan `compensation_sha256`. Minimal ada dua ID manusia fixture yang berbeda di seluruh actor dan confirmer. Peran yang sama boleh dirangkap; ini tidak mengklaim review independen.

`compensation_sha256` adalah SHA-256 UTF-8 dari `json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False)`, dengan `body` merupakan objek `compensation` tanpa kunci `confirmation`. Hash registry yang dipasok terpisah mencakup keseluruhan record. Jika alasan atau kontrol kosong, bukti hilang/berubah, hash salah, konfirmasi hilang/dicabut/kedaluwarsa, mandat tidak berlaku, scope berbeda, atau hanya satu ID fixture, hasil Hold. Kegagalan kontrol yang terikat dengan provenance fixture yang valid tetap No-Go.

Jalankan `python3 -B tools/evaluation/verify_independent_pin_local.py --output /tmp/sipandu-two-person-pin` dengan direktori output yang belum ada. Skenario mencakup Pass dua orang, Hold saat bukti hilang atau konfirmasi dicabut, dan No-Go ketika kontrol wajib gagal. Output dan archive adalah bukti uji sintetis, bukan persetujuan resmi. Validasi teknis tidak membuktikan kecukupan kontrol atau otoritas nyata; sumber keputusan resmi dan HITL tetap diperlukan untuk gate proyek.

Regresi lokal fixture terbaru: 77 unit test dan 12 skenario registry sesuai ekspektasi. Pada skenario dua orang, bukti dan konfirmasi lengkap menghasilkan Pass sintetis; bukti hilang atau konfirmasi dicabut menghasilkan Hold; kontrol wajib yang gagal pada kandidat terikat menghasilkan No-Go, termasuk ketika konfirmasi juga dicabut. Regresi job YAML offline dijalankan terpisah; ini bukan uji runner GitLab resmi atau approval aktual.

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

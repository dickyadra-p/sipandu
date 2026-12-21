# Adapter sumber approval · latihan sintetis offline

`approval_source.py` memeriksa dua snapshot **sintetis** yang terpisah: sumber keputusan serta sumber identitas dan mandat. CI latihan menyimpan `approval-source-review.json` dan hash sumber/policy/report. **Ini belum terhubung ke sumber resmi SiCepat**; sumber dan roster fixture dibuat lokal dan dapat dibuat ulang. Hasil positif adalah `Ready for human review`, dengan `actual_approval: Not run`.

## Yang diperiksa

| Topik | Kontrak fixture |
| --- | --- |
| Sumber dan revisi | Mode synthetic, source ID sesuai policy, fetch `complete`, snapshot terkini, serta revisi source pada event dan mandate. Snapshot parsial, usang atau berbeda menghasilkan Hold. |
| Keputusan | Tepat satu event per keputusan yang diwajibkan policy, status dan state yang sesuai, referensi subject fixture, target, fingerprint kandidat, waktu dan expiry cocok. Event hilang, revoked, rejected, konflik/duplikat atau berbeda scope menghasilkan Hold. |
| Identitas dan mandat | Actor harus cocok dengan tepat satu identitas manusia aktif dan tepat satu mandat current untuk keputusan, role dan target yang sama. Masa mandat harus mencakup waktu keputusan dan review. Identitas atau mandat hilang, ambigu, expired atau revoked menghasilkan Hold. |
| G1/G2/G5 | Policy fixture menguji sign-off bisnis/IT PRD, approval Intent, permintaan planning, permintaan execute dan keputusan bisnis/teknis/operator. Subject keputusan dicocokkan dengan hash PRD, ID/hash Intent yang disetujui dan ID/hash Plan dari crosswalk terpin. Urutan Intent → planning → execute diperiksa. Peran dan referensi fixture **bukan** penetapan SOP atau RACI SiCepat. [Detail traceability](TRACEABILITY_OFFLINE.md) |
| N/A applicability | Setiap record N/A harus memiliki event sumber yang cocok dengan actor, peran, status, waktu, source ref, target dan fingerprint; evidence/rationale tetap diperiksa validator applicability. N/A aksi deterministik tidak menonaktifkan kontrol agentic. |

Fixture saat ini menahan lebih dari satu event untuk satu keputusan, termasuk riwayat approval dan pencabutan. Ini pendekatan fail-closed, bukan implementasi resolusi riwayat resmi. Semua data source, authority, policy dan hash bersifat input lokal; konsistensi bukan bukti keaslian, currentness sistem resmi atau kewenangan manusia.

## Menjalankan

Ikuti [latihan binding](../CANDIDATE_BINDING_OFFLINE.md): setelah membuat binding dan manifest fixture, `synthetic_approval_source.py` membuat `decisions.json`, `authority.json`, dan crosswalk dokumen fixture. `ci_review.py` menerima kedua snapshot, crosswalk dan hash terpisah. Gunakan output baru; generator tidak mengakses jaringan atau menulis approval eksternal.

CI memberi **Pass untuk review sintetis** hanya jika assessment, applicability, binding, provenance, adapter approval dan suite siap. Jika sumber/mandat tidak dapat divalidasi, **Hold**. Bila kontrol wajib gagal pada kandidat yang memiliki binding dan provenance sintetis yang sesuai, **No-Go** tetap didahulukan meskipun approval belum lengkap. Hasil fixture tidak mengotorisasi release atau memberi persetujuan manusia.

## Sebelum integrasi sumber resmi

Pemilik SOP/PM, Context Circuit, identitas/RACI, domain dan platform perlu mengonfirmasi sumber serta referensi versi yang sah, actor dan delegasi, cara read-only, freshness, pagination, urutan event, pencabutan/supersession, dan scope. Setelahnya bangun adapter sumber nyata dengan identitas minimum dan uji bersama owner; jangan menyatakan mode live siap hanya dengan mengganti `mode` atau nama source fixture. Policy produksi, peran, masa berlaku dan sumber otoritatif belum disepakati di sini. [Rancangan lengkap](../../governance/APPROVAL_VERIFICATION.md) · [Rencana validasi](../../governance/VERIFICATION_ROADMAP.md).

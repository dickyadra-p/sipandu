# Assessment profil dan aksi · latihan lokal sintetis

Job CI contoh mensyaratkan assessment **semua enam profil** yang terikat ke target: untuk setiap profil, `triggered`/`not_triggered`, alasan dan rujukan fixture. `unknown`, profil hilang, konflik dengan `active_profiles`, target berbeda atau sumber fixture kosong → Hold. Field `action_behavior.kind` adalah `none`, `deterministic`, `agentic`, atau `mixed`, dengan alasan dan rujukan. Untuk PROF-ACTION: deterministik memerlukan suite `action`, agent memerlukan `agentic`, campuran memerlukan keduanya. Konflik assessment dan suite → Hold. Ini hanya pengecekan konsistensi; agent dan owner tetap harus menilai apakah klaim dan sumber itu benar.

Suite `action` menggunakan pemeriksaan bersama untuk izin, approval, efek samping dan idempotensi retry. Runner menyertakan hash implementasi bersama pada hasil. Kasus, state dan approval demo **sintetis**; nama suite tidak membuktikan ada atau tidak ada AI pada proyek. Semua topik PROF-ACTION tetap dipersyaratkan pada katalog, di samping evaluasi suite. Jenis perilaku harus ditinjau untuk scope nyata.

Untuk aksi deterministik, kontrol approval dapat menjadi N/A dalam fixture bila alasan, evidence dan keputusan HITL sintetis memenuhi kontrak pada [latihan N/A approval](ACTION_APPROVAL_NA_OFFLINE.md). Konfirmasi ini hanya berlaku untuk scope suite deterministik; approval agentic tidak dinonaktifkan. Jangan membuat approval fiktif agar lulus.

## Coba satu fixture

Di root repo dan memakai direktori output baru:

```sh
synthetic_commit=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
python3 tools/evaluation/prepare_bound_fixture.py --root . \
  --output out/action-fixture --commit "$synthetic_commit" --action-kind deterministic
python3 tools/evaluation/synthetic_provenance.py --root . \
  --binding out/action-fixture/binding.json --output out/action-fixture/provenance.json
python3 tools/evaluation/synthetic_approval_source.py --root . \
  --binding out/action-fixture/binding.json --manifest out/action-fixture/manifest.json \
  --decisions out/action-fixture/decisions.json --authority out/action-fixture/authority.json
catalog_hash="$(shasum -a 256 tools/evaluation/profile_catalog.v1.json | cut -d ' ' -f 1)"
provenance_policy_hash="$(shasum -a 256 tools/evaluation/provenance_policy.synthetic.json | cut -d ' ' -f 1)"
approval_policy_hash="$(shasum -a 256 tools/evaluation/approval_policy.synthetic.json | cut -d ' ' -f 1)"
trace_hash="$(shasum -a 256 out/action-fixture/decisions-traceability.json | cut -d ' ' -f 1)"
python3 tools/evaluation/ci_review.py \
  --project out/action-fixture/project.json --manifest out/action-fixture/manifest.json \
  --inventory out/action-fixture/inventory.json --binding out/action-fixture/binding.json \
  --assessment out/action-fixture/assessment.json --expected-commit "$synthetic_commit" \
  --provenance out/action-fixture/provenance.json \
  --expected-provenance-policy-sha256 "$provenance_policy_hash" \
  --approval-source out/action-fixture/decisions.json --authority-source out/action-fixture/authority.json \
  --expected-approval-policy-sha256 "$approval_policy_hash" \
  --traceability out/action-fixture/decisions-traceability.json --expected-traceability-sha256 "$trace_hash" \
  --expected-catalog-sha256 "$catalog_hash" --output out/action-review
```

Untuk latihan agent atau gabungan, gunakan `--action-kind agentic` atau `mixed` dan direktori baru. Generator juga dapat menghasilkan contoh onboarding tanpa aksi dengan default `none`. `assessment.json` berbeda dari proposal standalone `profile_mapper.py`: untuk CI ia membawa mode dan target yang cocok. [Detail binding](../CANDIDATE_BINDING_OFFLINE.md) · [kontrak CI](CI_CD.md).

## Hasil regresi lokal

Verifier membaca script YAML sebenarnya lalu menjalankannya lokal. Pengujian sebelumnya mencakup **25 skenario job**; kasus N/A approval tambahan dijelaskan pada [hasil N/A](ACTION_APPROVAL_NA_OFFLINE.md).

| Kasus | Verdict sintetis yang diharapkan |
| --- | --- |
| Assessment dan bukti lengkap, aksi deterministik / agentic / campuran | Pass untuk review, masing-masing memakai `action` / `agentic` / keduanya |
| Assessment hilang, profil dihapus, unknown, konflik atau target berubah | Hold |
| Jenis aksi tidak cocok dengan suite | Hold |
| Kontrol aksi gagal dan kandidat/capture terikat | No-Go |
| Bukti gagal tetapi kandidat tidak terikat | Hold, karena kegagalan belum dapat diatribusikan |
| Topik katalog, inventory atau binding hilang/tidak cocok | Hold |

Verifier memeriksa hash artifact termasuk `profile-assessment-review.json`; ini arsip **lokal**, bukan bukti upload atau hasil runner GitLab resmi. Tes integrasi tambahan memeriksa No-Go yang terikat tetap didahulukan walaupun assessment hilang. Fixture lintas sicepat-testing diuji terpisah.

## Batas sebelum live

- CI gabungan dan binding ini masih **synthetic-only**. `offline-replay`/live tetap Hold untuk review sumber resmi. Approval sebenarnya Not run.
- Referensi `fixture://`, deklarasi profil dan hash tidak membuktikan sumber, konfigurasi efektif, identitas pemilik atau provenance build/capture. Pernyataan yang konsisten tetapi tidak benar tetap mungkin; pemilik domain harus meninjau sumber resmi dan policy harus diproteksi.
- Katalog masih provisional. Assess semua profil tidak menjamin daftar profil atau risiko sudah lengkap; penilaian lintas proyek dan kontrol tambahan tetap diperlukan.
- Evaluasi action mereplay capture; ini bukan pembuktian bahwa service nyata menegakkan kontrol. Adapter dan tes integrasi pada lingkungan yang diizinkan tetap diperlukan.

[Rencana integrasi resmi](../../governance/VERIFICATION_ROADMAP.md) · [Review katalog](../../governance/CONTROL_CATALOG_REVIEW.md)

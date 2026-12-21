# Katalog profil dan binding kandidat · latihan offline

CI sintetis mensyaratkan daftar topik dari [katalog provisional v1](../../tools/evaluation/profile_catalog.v1.json) untuk semua profil dan suite terpilih. Hash katalog harus dipasok secara terpisah dari konfigurasi yang ditinjau; inventory harus memuat hash yang sama dan seluruh ID yang diwajibkan katalog. Tambahkan check spesifik proyek, bukti dan reviewer sesuai risiko. Katalog seed bukan bukti seluruh risiko sudah tercakup atau kebijakan organisasi telah disetujui. Usulan N/A untuk check kondisional tetap membutuhkan bukti dan review manusia yang sesuai; minimum CTRL tidak boleh N/A.

## Binding sintetis

Binding mengaitkan source commit, hash file komponen dan kandidat. Komponen minimum adalah build dan config; corpus, model, prompt, harness, dataset atau tools-policy dipicu oleh suite dan profil. `candidate_fingerprint` adalah SHA-256 JSON canonical dari `{schema_version, source_commit, components}` dengan daftar komponen dan hash-nya. Runner memeriksa target gabungan, commit independen, isi file, hash capture, fingerprint candidate dalam capture dan fingerprint tiap suite. Kasus missing/mismatch menghasilkan Hold.

```sh
synthetic_commit=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
python3 tools/evaluation/prepare_bound_fixture.py \
  --root . --output out/bound-fixture --commit "$synthetic_commit" --with-gen
python3 tools/evaluation/synthetic_provenance.py --root . \
  --binding out/bound-fixture/binding.json --output out/bound-fixture/provenance.json
python3 tools/evaluation/synthetic_approval_source.py --root . \
  --binding out/bound-fixture/binding.json --manifest out/bound-fixture/manifest.json \
  --decisions out/bound-fixture/decisions.json --authority out/bound-fixture/authority.json
catalog_hash="$(shasum -a 256 tools/evaluation/profile_catalog.v1.json | cut -d ' ' -f 1)"
provenance_policy_hash="$(shasum -a 256 tools/evaluation/provenance_policy.synthetic.json | cut -d ' ' -f 1)"
approval_policy_hash="$(shasum -a 256 tools/evaluation/approval_policy.synthetic.json | cut -d ' ' -f 1)"
trace_hash="$(shasum -a 256 out/bound-fixture/decisions-traceability.json | cut -d ' ' -f 1)"
python3 tools/evaluation/ci_review.py \
  --project out/bound-fixture/project.json \
  --manifest out/bound-fixture/manifest.json \
  --inventory out/bound-fixture/inventory.json \
  --binding out/bound-fixture/binding.json \
  --assessment out/bound-fixture/assessment.json \
  --provenance out/bound-fixture/provenance.json \
  --expected-provenance-policy-sha256 "$provenance_policy_hash" \
  --approval-source out/bound-fixture/decisions.json --authority-source out/bound-fixture/authority.json \
  --expected-approval-policy-sha256 "$approval_policy_hash" \
  --traceability out/bound-fixture/decisions-traceability.json --expected-traceability-sha256 "$trace_hash" \
  --expected-commit "$synthetic_commit" --expected-catalog-sha256 "$catalog_hash" \
  --output out/bound-review
```

Gunakan direktori baru dan output lokal. Seluruh komponen, capture dan peran manusia di fixture adalah simulasi. Bila ingin melatih pengikatan ke build Go A pada dry run lokal, `prepare_bound_fixture.py` dapat menerima `--source-manifest` ke `G3-manifest-A.json` dan `--source-dir` ke direktori `local-staging` dari dry run yang sama. Script memeriksa commit dan hash tiga file lokal sebelum menyalin. Capture tetap replay buatan; ini belum membuktikan capture dihasilkan oleh binary tersebut.

Receipt sintetis memeriksa kecocokan source snapshot → klaim build/material → klaim capture → klaim pengamatan target, termasuk waktu dan identitas fixture. Semua klaim dibuat lokal oleh generator yang sama. Hash hanya membuktikan konsistensi byte terhadap input; ia tidak membuktikan siapa membangun komponen, apakah source benar-benar membangun artifact, atau bahwa capture berasal dari eksekusi kandidat. Untuk rilis nyata, proyek memerlukan build provenance/attestation dan capture adapter dari jalur terpercaya, pengikatan target/deployment serta verifikasi sumber independen. CI contoh tetap menahan mode non-synthetic. [Detail provenance sintetis](ci/PROVENANCE_OFFLINE.md). Approval resmi mengikuti [kontrak adapter](../governance/APPROVAL_VERIFICATION.md#rancangan-kontrak-adapter-sumber-resmi).

## Dokumen dan nilai bisnis

`tools/docs_readiness.py` dapat memeriksa keberadaan marker literal dan placeholder pada daftar dokumen proyek yang ditetapkan reviewer. Ia tidak memverifikasi SOP, makna, link, sumber atau approval. Baseline, ROI, UAT dan acceptance live tetap harus diukur dan disetujui oleh owner yang sesuai; angka fixture tidak boleh diangkat menjadi bukti live.

[Hasil uji lokal dan gap](ci/HASIL_CATALOG_BINDING_LOKAL.md)

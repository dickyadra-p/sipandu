# N/A approval untuk aksi deterministik · lokal sintetis

Kontrol approval pada suite `action` dapat berstatus `not_applicable` bila seluruh aksi dalam scope suite tersebut memang tidak memerlukan persetujuan manusia menurut kebijakan yang berlaku dan keputusan applicability dikonfirmasi pemilik domain. Ini berbeda dari persetujuan untuk **menjalankan aksi** atau melakukan release. Pemilik kebijakan menentukan apakah N/A boleh; jangan gunakan N/A untuk menghindari kontrol yang berlaku.

## Kontrak fixture dan pemeriksaan

1. Suite aksi menetapkan `controls.approval` dengan `status: not_applicable`, `reason`, dan `review_ref`. Tidak boleh ada test case approval pada suite itu. Izin aksi, efek samping dan retry tetap wajib. Jika hanya sebagian aksi tidak membutuhkan approval, pisahkan scope/target evaluasi; N/A ini mencakup **seluruh suite aksi deterministik**.
2. Manifest applicability berisi satu record kondisional `ACTION-APPROVAL-DETERMINISTIC` berstatus `N/A`, juga tercantum dalam inventory. Kontrol seed `ACTION-APPROVAL` tetap `Applicable`: kebijakan umum tetap harus dinilai; record tambahan membatasi keputusan N/A pada suite deterministik.
3. Record mencantumkan `rationale`, `limitations`, `reassess_on`, `evidence_refs` serta keputusan manusia `Approved/current`, identitas/peran dan sumber, `mode`, target project/environment/scope/revision, `candidate_fingerprint`, `observed_at` dan `expires_at`. Alasan dan sumber keputusan harus cocok dengan `reason` dan `review_ref` di suite. Perubahan kandidat, scope, data, policy atau dampak memicu peninjauan ulang.
4. Runner action menerima manifest yang sama dengan yang dinilai CI dan target gabungan dari runner. Ia memeriksa seluruh field dan waktu serta kecocokan fingerprint. Pada latihan, rujukan harus `fixture://` dan mode sintetis; deklarasi ini tidak membuktikan siapa yang benar-benar menyetujui atau kebenaran evidence.
5. Jika bukti atau konfirmasi kurang, salah target/kandidat, pending, revoked atau expired, approval suite `Blocked` dan CI **Hold**. Jika kontrol wajib lain terverifikasi gagal untuk kandidat terikat, verdict tetap **No-Go**. Semua checks lulus dengan N/A yang valid memberi **Pass untuk review sintetis**, bukan approval rilis nyata.

Suite `agentic` tidak menerima N/A approval ini. Pada scope campuran, suite `action` dapat memakai record N/A terpisah, sementara suite `agentic` tetap menguji approval sebagai kontrol wajib. Pemanggilan action tanpa manifest/target yang cocok menahan N/A. Mode non-synthetic belum memverifikasi approval melalui sumber resmi dan tetap tidak layak untuk keputusan live.

## Menjalankan fixture

Gunakan direktori baru dari root repo; perintah ini mengubah fixture sintetis yang baru dibuat, bukan record eksternal:

```sh
synthetic_commit=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
python3 tools/evaluation/prepare_bound_fixture.py --root . \
  --output out/action-na-fixture --commit "$synthetic_commit" --action-kind mixed
python3 tools/evaluation/action_na_fixture.py --fixture out/action-na-fixture
python3 tools/evaluation/synthetic_provenance.py --root . \
  --binding out/action-na-fixture/binding.json --output out/action-na-fixture/provenance.json
python3 tools/evaluation/synthetic_approval_source.py --root . \
  --binding out/action-na-fixture/binding.json --manifest out/action-na-fixture/manifest.json \
  --decisions out/action-na-fixture/decisions.json --authority out/action-na-fixture/authority.json
catalog_hash="$(shasum -a 256 tools/evaluation/profile_catalog.v1.json | cut -d ' ' -f 1)"
provenance_policy_hash="$(shasum -a 256 tools/evaluation/provenance_policy.synthetic.json | cut -d ' ' -f 1)"
approval_policy_hash="$(shasum -a 256 tools/evaluation/approval_policy.synthetic.json | cut -d ' ' -f 1)"
trace_hash="$(shasum -a 256 out/action-na-fixture/decisions-traceability.json | cut -d ' ' -f 1)"
python3 tools/evaluation/ci_review.py \
  --project out/action-na-fixture/project.json --manifest out/action-na-fixture/manifest.json \
  --inventory out/action-na-fixture/inventory.json --binding out/action-na-fixture/binding.json \
  --assessment out/action-na-fixture/assessment.json --expected-commit "$synthetic_commit" \
  --provenance out/action-na-fixture/provenance.json \
  --expected-provenance-policy-sha256 "$provenance_policy_hash" \
  --approval-source out/action-na-fixture/decisions.json --authority-source out/action-na-fixture/authority.json \
  --expected-approval-policy-sha256 "$approval_policy_hash" \
  --traceability out/action-na-fixture/decisions-traceability.json --expected-traceability-sha256 "$trace_hash" \
  --expected-catalog-sha256 "$catalog_hash" --output out/action-na-review
```

Hasil `reports/action.json` menunjukkan approval N/A; `reports/agentic.json` tetap memuat pengujian approval. Fixture N/A dan semua approval yang dinyatakan dalamnya adalah simulasi. Jangan menyalin keputusan ini ke proyek nyata.

## Cakupan uji

Regresi lokal memeriksa N/A valid; konfirmasi hilang/oleh agent/pending/revoked/expired; alasan atau evidence kosong; target, fingerprint, mode dan referensi berbeda; N/A tanpa manifest; dan larangan N/A pada kontrol lain maupun suite agentic. Uji campuran memeriksa approval agentic tetap wajib dan kegagalannya tetap No-Go. Job YAML lokal juga menghasilkan artifact Pass, Hold dan No-Go. Hash dan hasil aktual disimpan di laporan run lokal; tidak ada job GitLab resmi atau approval live baru.

Sumber keputusan, kewenangan reviewer, provenance build/capture dan kesesuaian policy tetap memerlukan [verifikasi resmi](../../governance/VERIFICATION_ROADMAP.md).

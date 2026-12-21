# Hasil uji katalog dan binding · lokal sintetis

Uji menggunakan salinan bersih scaffold dengan perubahan lokal, Go 1.26.10, dan fixture Context Circuit yang dipin. Semua approval, corpus dan capture adalah sintetis; tidak ada ClickUp atau deploy.

| Skenario | Hasil |
| --- | --- |
| Inventory lengkap, binding dan approval fixture sesuai | CI Pass; keputusan release nyata Not run |
| `GEN-RUBRIC`, `GEN-SCHEMA`, `GEN-FALLBACK` dihapus dari inventory dan manifest | Hold: topik yang diwajibkan katalog hilang |
| Approval N/A pending | Hold |
| Hash komponen, commit atau hash katalog berbeda | Hold |
| Kontrol wajib gagal dan kandidat terikat, termasuk bila approval pending | No-Go |
| Kontrol gagal tetapi binding tidak valid | Hold: kegagalan belum terbukti milik kandidat |
| Approval sumber sintetis valid / revoked / salah target / mode live | Ready for human review / Hold / Hold / Hold; approval nyata Not run |

Build Go fixture A, config dan corpus telah dicocokkan byte-nya dengan manifest G3; fingerprint kandidat dan hash capture lalu diperiksa untuk setiap suite. Capture adalah replay yang disiapkan untuk latihan dan tidak membuktikan ia dihasilkan binary tersebut. Perubahan ini menegakkan konsistensi lokal, bukan provenance pada target nyata.

Verifier YAML lokal menguji 15 skenario Pass/Hold/No-Go beserta hash artifact. Fixture lintas repo `sicepat testing` yang disesuaikan di worktree terpisah menguji 24/24 kasus sintetis. Hasil ini bukan bukti job atau upload artifact GitLab resmi.

**Gap yang tetap terbuka:** katalog masih provisional dan tidak otomatis mencakup semua risiko proyek; pin harus berasal dari konfigurasi terlindungi yang disetujui. Attestation build/capture dan source approval resmi belum terintegrasi atau diverifikasi. Dokumen dengan placeholder masih Hold pada pemeriksaan struktural; SOP, UAT, baseline/ROI dan outcome nyata memerlukan pemilik yang berwenang. Mode live tetap Hold. [Kontrak dan batas](../CANDIDATE_BINDING_OFFLINE.md) · [Rancangan approval](../../governance/APPROVAL_VERIFICATION.md)

# SLR Bibliometrik

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25653033.svg)](https://doi.org/10.5281/zenodo.25653033)

![Sampul SLR Bibliometrik](gambar/sampul.png)

Versi 1.3.0

Memandu tinjauan literatur sistematis yang digabung dengan analisis bibliometrik di Claude, dari pencarian sampai celah riset dan draf naskah. Alurnya mengikuti [B-SLR sepuluh langkah](https://doi.org/10.1111/ijmr.12381) dan PRISMA 2020.

**Pasang di Claude:** aktifkan "Create and edit files" di Settings > Capabilities, buka Customize > Plugins > Add > Upload plugin, lalu pilih berkas ZIP plugin ini. ZIP dari tombol Code > Download ZIP di GitHub juga bisa dipakai. Setelah itu tulis salah satu:

- "Kerjakan SLR dan bibliometrik tentang ... secara otomatis sampai draf." Claude berhenti di tiga titik persetujuan.
- "Bantu saya membuat SLR dan bibliometrik tentang ..." untuk bekerja langkah demi langkah.

**Baru di versi 1.3:** semua peta jaringan di naskah, yaitu kopling dokumen, kata kunci, ko-sitasi, dan kolaborasi negara, digambar dengan VOSviewer dan masuk otomatis. Ini memerlukan Chrome atau Edge; bila tidak ada, simpan gambarnya lewat ikon kamera di peta.

**Baru di versi 1.1**

- PICOC lengkap, kriteria inklusi dan eksklusi berkode, serta kueri yang disusun dari Population, Intervention, dan Context untuk OpenAlex, Scopus, Web of Science, PubMed, dan IEEE Xplore.
- Lebih dari 30 grafik bibliometrix di R dengan galeri, termasuk historiograf, evolusi tema, dan lonjakan kata kunci.
- Lensa tema dengan UpSet plot, bola salju satu putaran, uji buta penyaringan, dan penilaian mutu studi.
- Kerangka naskah IMRaD yang lebih rinci, dengan pemeriksaan angka dan koherensi.

**Data yang bisa dibaca:** ekspor Scopus (CSV), Web of Science (plain text), PubMed (.nbib), RIS, BibTeX, dan Publish or Perish (CSV), atau pencarian langsung ke OpenAlex.

**Izin data:** [ketentuan Scopus](https://www.elsevier.com/legal/elsevier-website-terms-and-conditions/elsevier-scopus-terms-and-conditions) melarang unduhan otomatis dan membatasi pemakaian datanya dengan alat AI. Tanyakan ke perpustakaan kampus sebelum mengunggah ekspor Scopus ke Claude. Skrip di plugin ini juga bisa dijalankan sendiri di komputer, tanpa AI.

**Yang dihasilkan** di folder `proyek-slr`:

| Berkas | Isi |
| --- | --- |
| `protokol.md` | PICOC, pertanyaan, kriteria, kueri setiap basis data, dan butir mutu |
| `korpus.csv`, `duplikat.csv`, `log.csv` | Data gabungan, duplikat, dan catatan setiap langkah |
| `saringan.xlsx` | Lembar penyaringan untuk dua orang, dengan kappa Cohen |
| `peta/` | Tabel, gambar SVG, dan berkas untuk VOSviewer desktop |
| `peta/vosviewer-*.html`, `.png` | Peta interaktif VOSviewer Online dan gambarnya untuk naskah |
| `peta/hasil/galeri.html` | Lebih dari 30 grafik bibliometrix, bila R tersedia |
| `lensa.svg`, `uji-buta.xlsx` | Irisan tema dan lembar uji buta penyaringan |
| `peta/analisis.R` | Skrip bibliometrix yang bisa dijalankan sendiri, dan `Rscript analisis.R shiny` untuk biblioshiny |
| `ekstraksi.xlsx` | Matriks ekstraksi dengan kolom kutipan dan halaman |
| `celah-bukti.md` | Kandidat celah riset beserta angka dan id dokumennya |
| `prisma.svg`, `laporan.html` | Diagram alur dan laporan |
| `naskah.docx`, `pustaka.bib` | Draf naskah IMRaD dan daftar pustaka |

**Internet:** pencarian dan pelengkapan referensi memerlukan `api.openalex.org`, dan unduhan teks penuh terbuka memerlukan `pmc-oa-opendata.s3.amazonaws.com`. Tambahkan situsnya di Settings > Capabilities > Allowed websites, atau unggah ekspor basis data saja.

**Mencoba di komputer** dengan Python 3.9 atau lebih baru, tanpa pustaka tambahan:

    python3 skills/slr-bibliometrik/scripts/slr.py gabung skills/slr-bibliometrik/contoh/openalex-ai-generatif.csv
    python3 skills/slr-bibliometrik/scripts/slr.py peta
    python3 skills/slr-bibliometrik/scripts/slr.py laporan

Data contoh diambil dari OpenAlex pada 26 Desember 2026 dan belum disaring.

**Batas:** Dalam mode otomatis, usulan Claude dipakai sementara dan semua hasil dicap PENDAHULUAN sampai orang memeriksanya. Draf naskah harus dibaca dan diperbaiki penulis. Klaster menunjukkan kemiripan daftar pustaka, bukan mutu studi. Jumlah klaster bisa berbeda dari VOSviewer atau bibliometrix karena algoritmanya berbeda. R tidak tersedia di semua akun Claude; bila tidak ada, jalankan `analisis.R` di komputer sendiri.

**Privasi:** kueri dan DOI dikirim ke OpenAlex. Skrip tidak mengirim abstrak, keputusan penyaringan, atau naskah.

**Komponen lain:** [VOSviewer Online](https://github.com/neesjanvaneck/VOSviewer-Online), lisensi MIT, hak cipta CWTS, Leiden University. Pemendek tautan di dalamnya dimatikan supaya tidak menghubungi situs luar. bibliometrix tidak disertakan; skrip R memasangnya dari CRAN.

**Sitasi:** Benny Sukma Negara. (2026). *SLR Bibliometrik* (Versi 1.0.0) [Perangkat lunak]. Zenodo. https://doi.org/10.5281/zenodo.25653033. DOI ini menunjuk ke versi 1.0.0; versi 1.3.0 mendapat DOI sendiri setelah dirilis.

**Lisensi:** [MIT](LICENSE), hak cipta 2026 Benny Sukma Negara. VOSviewer Online tetap memakai [lisensinya sendiri](skills/slr-bibliometrik/aset/vosviewer-online.LICENSE.txt).

Proyek mandiri, bukan produk resmi Anthropic, CWTS, atau pengembang bibliometrix.

# Dasar metode

## Sepuluh langkah B-SLR dan perintahnya

| Langkah | Isi | Di plugin ini |
| --- | --- | --- |
| 1 | Pertanyaan, PICOC, dan batas studi | `rancang`, `protokol.md` |
| 2 | Kueri dari P, I, dan konteks | `rancang`, `cari`, `gold` |
| 3 | Pemilihan basis data | protokol bagian 3 |
| 4 | Penyaringan data dan cek silang | `gabung`, `duplikat.csv` |
| 5 | Pembersihan | `saring`, `cek-saring`, `bola-salju`, `uji-buta` |
| 6 | Pendekatan bibliometrik | `peta`, `grafik` |
| 7 | Penamaan topik klaster | `nama` |
| 8 | Pengurutan dan pemilihan sampel | `pilih` |
| 9 | Telaah sistematis | `teks`, `nilai-teks`, `matriks`, `isi` |
| 10 | Kontribusi teoretis | `lensa`, `celah`, `draf`, `susun` |

Sumber: Marzi, G., Balzano, M., Caputo, A., & Pellegrini, M. M. (2025). Guidelines for Bibliometric-Systematic Literature Reviews: 10 steps to combine analysis, synthesis and theory development. *International Journal of Management Reviews, 27*, 81-103. https://doi.org/10.1111/ijmr.12381

## Cara menghitung

- **Kopling bibliografis.** Dua dokumen terhubung bila mengutip referensi yang sama. Bobotnya jumlah referensi bersama dibagi akar hasil kali jumlah referensi keduanya. Metode ini menonjolkan perkembangan terbaru; ko-sitasi lebih cocok untuk sejarah bidang dan dihitung oleh `analisis.R` lewat bibliometrix.
- **Klaster.** Algoritma Louvain dengan modularitas. VOSviewer memakai normalisasi dan algoritma yang berbeda, jadi jumlah klasternya bisa tidak sama. Tulis alat yang benar-benar dipakai di naskah.
- **Ukuran klaster minimal** 10 persen dari dokumen, sesuai saran Marzi dkk. Klaster yang lebih kecil digabung ke klaster yang paling terkait.
- **Kestabilan.** Rata-rata adjusted Rand index antara hasil terpilih dan ulangan dengan urutan acak berbeda. Nilai 1 berarti selalu sama. Batas 0,6 dan batas modularitas 0,3 adalah patokan praktis, bukan uji statistik.
- **Sitasi ternormalisasi (NC).** Sitasi dibagi rata-rata sitasi dokumen seangkatan di korpus ini.
- **CBIS.** NC, jumlah tautan, dan kekuatan tautan masing-masing diskalakan ke 1-10, lalu dikalikan.
- **Peta tematik.** Kata kunci dikelompokkan dengan indeks ekuivalensi. Sentralitas adalah 10 kali jumlah kaitan ke luar kelompok, kepadatan 100 kali jumlah kaitan di dalam dibagi banyaknya kata. Sumbu gambar memakai peringkat.
- **Referensi Scopus** dicocokkan lewat 45 huruf pertama judulnya, karena penulisannya tidak seragam. Referensi tanpa judul bisa tidak terhitung.
- **Nama penulis** dicocokkan lewat nama akhir dan inisial. Orang berbeda dengan nama yang sama, seperti Wang L, akan tergabung. Jangan menarik kesimpulan tentang orang dari tabel ini.
- **Negara** dihitung per dokumen dari semua afiliasi, bukan hanya penulis korespondensi. Angkanya berbeda dari tabel negara di bibliometrix.

- **Lonjakan kata kunci.** Automaton dua keadaan Kleinberg, s = 2 dan gamma = 1. Pada rentang tahun pendek, lonjakan hanya petunjuk.
- **SCP dan MCP.** Dokumen menurut negara penulis pertama, ditulis dalam satu negara atau lintas negara.

## Uji penyaringan

- **Recall gold.** Bagian artikel acuan yang tertangkap kueri. Artikelnya dipilih sebelum kueri dijalankan.
- **Rasio kueri.** Bagian rekaman tersaring yang lolos judul dan abstrak. Nilai rendah berarti kueri terlalu lebar.
- **Uji buta.** Sampel acak 15 persen, paling sedikit 20 rekaman, dinilai orang tanpa melihat usulan AI. Laporkan kesepakatan dan kappa Cohen.
- **Bola salju.** Satu putaran rujukan dan pengutip dari dokumen yang lolos, dibatasi istilah Population dan Intervention.

## Mencari celah

- **Lensa tema.** Dokumen dihitung bila judul, abstrak, atau kata kuncinya cocok dengan pola. Perkiraan bila acak adalah jumlah lensa A kali jumlah lensa B dibagi jumlah dokumen. Pola bisa luput atau salah tangkap, jadi baca contohnya.
- **Topik yang jarang bertemu.** Kata kunci yang muncul di 2,5 sampai 40 persen dokumen dipasangkan. Pasangan dicatat bila kemunculan bersamanya paling banyak sepertiga dari harapan bila acak (frekuensi A kali frekuensi B dibagi jumlah dokumen). Lalu jumlahnya dihitung ulang di OpenAlex. Bila di sana ada 10 atau lebih, atau tiga kali harapan, pasangan ditandai kemungkinan bukan celah. Batas ini patokan praktis.
- **Klaster yang jarang terhubung.** Bobot kopling antara dua klaster dibagi bobot yang diharapkan dari total keduanya.
- **Naik dan turun.** Porsi dokumen yang memuat kata kunci, sebelum dan sejak sepertiga waktu terakhir.
- **Tabel silang.** Kolom ekstraksi yang disilangkan. Sel kosong bisa juga berarti gabungannya tidak masuk akal, atau ekstraksinya belum lengkap.
- **Kalimat penulis.** Kalimat abstrak tentang keterbatasan dan penelitian lanjutan, dikutip apa adanya.

## Jumlah artikel untuk telaah mendalam

Marzi dkk. mencatat rata-rata sekitar 100 dokumen (simpangan baku 40) pada jurnal tinjauan terkemuka. Bila korpus berada di kisaran itu, semuanya ditelaah. Bila lebih besar, ambil dari setiap klaster, tidak kurang dari 10 persen isi klaster.

## Pelaporan

**PRISMA 2020** adalah panduan utama: https://www.prisma-statement.org. Lengkapi 27 butirnya di formulir resmi. Kotak "Dipetakan secara bibliometrik" dan "Tidak dipilih untuk telaah mendalam" pada diagram adalah tambahan plugin ini, jadi jelaskan di keterangan gambar.

**BIBLIO** (20 butir, untuk tinjauan bibliometrik biomedis) menambah hal yang sering terlupa:
- judul menyebut bibliometrik, topik, dan rentang tahun
- alasan memilih rentang tahun
- semua sumber data, tanggal, dan kata pencarian
- sitasi menurut tahun, jenis dokumen, negara, penulis, jurnal, dan institusi
- peta dan tren beserta perangkat lunaknya
- kekuatan dan keterbatasan

Sumber: https://doi.org/10.1186/s13643-023-02410-2. Tabel institusi ada di `peta/institusi.csv`.

## Mengungkapkan pemakaian AI

Cochrane, Campbell, JBI, dan CEE menyatakan bahwa penulis tetap bertanggung jawab penuh, pemakaian AI harus beralasan dan diawasi orang, dan AI yang memberi atau mengusulkan penilaian harus dilaporkan: https://doi.org/10.11124/JBIES-25-00480. PRISMA-trAIce merinci apa yang dilaporkan, tetapi statusnya masih usulan: https://doi.org/10.2196/80247.

Contoh, sesuaikan dengan yang benar-benar dilakukan:

Bila mode `ai` dipakai, tulis jumlah rekaman yang diputuskan AI dan siapa yang memeriksanya. Hasil itu pendahuluan sampai orang memutuskan.

> Claude ([model dan versi], Anthropic) dipakai pada [tanggal] untuk mengusulkan keputusan penyaringan judul dan abstrak. Setiap usulan disertai kutipan dari rekaman. Dua penulis memutuskan secara terpisah tanpa melihat usulan tersebut (kappa Cohen = …). Usulan AI sama dengan keputusan akhir pada … dari … rekaman, dan … artikel yang masuk semula diusulkan keluar. Semua keputusan akhir dibuat oleh penulis.

Angkanya ada di keluaran `cek-saring`. Bila penyaring melihat usulan sebelum memutuskan, tulis demikian, karena kesepakatannya bisa terpengaruh.

## Keterbatasan yang biasanya perlu ditulis

- Abstrak, kata kunci, dan referensi di OpenAlex tidak selalu lengkap. Kata kuncinya dibuat mesin, bukan oleh penulis.
- Jurnal nasional yang tidak terindeks bisa luput. Pertimbangkan pencarian manual di Garuda atau SINTA, dan catat hasilnya.
- Artikel baru belum sempat dikutip.
- Penyaringan oleh satu orang, bila memang demikian.

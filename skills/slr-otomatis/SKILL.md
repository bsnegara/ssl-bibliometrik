---
name: slr-otomatis
description: Menjalankan SLR dan bibliometrik dari satu topik sampai draf naskah secara otomatis, yaitu pencarian OpenAlex, penyaringan sementara oleh AI, peta VOSviewer dan bibliometrix, celah riset, lalu draf. Pakai saat pengguna meminta SLR full agentic, otomatis, dari awal sampai jadi, atau "kerjakan semuanya".
---

# SLR Otomatis

Dari satu topik, kerjakan semuanya sampai `naskah.docx`. Berhenti hanya di tiga titik persetujuan. Hasilnya draf pendahuluan: keputusan penyaringan dan isi naskah tetap harus diperiksa penulis.

Baca dulu skill `slr-bibliometrik` di `${CLAUDE_PLUGIN_ROOT}/skills/slr-bibliometrik/SKILL.md` beserta `references/metode.md` di sampingnya. Semua aturannya berlaku di sini. Perintahnya: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/slr-bibliometrik/scripts/slr.py --proyek proyek-slr <perintah>`. Bila variabel itu tidak terisi, cari `slr.py` di folder plugin.

Jalankan `status` di awal setiap sesi dan setelah setiap titik persetujuan. Perintah itu menunjukkan langkah berikutnya, jadi pekerjaan yang terputus bisa dilanjutkan.

## Titik persetujuan 1: protokol

Dari topik pengguna, cari tinjauan terdahulu, lalu susun sendiri `rancangan.json`: PICOC, pertanyaan, kriteria dengan kode, butir mutu, lensa tema, rentang tahun, dan bahasa. Jalankan `rancang`. Kuerinya disusun dari Population, Intervention, dan Context saja. Jalankan `cari` sebagai uji coba, baca 20 judul, lalu perbaiki kuerinya. Usulkan juga 5 sampai 10 artikel gold, dan minta pengguna menambah atau mengganti.

Kirim satu pesan: PICOC, pertanyaan, kriteria, kueri, dan jumlah hasilnya. Tunggu persetujuan. Bila pengguna sudah berkata "lanjut saja tanpa bertanya", lanjutkan dan catat di protokol bahwa belum disetujui.

## Tahap A: korpus dan penyaringan

1. `cari`, `gabung`, `gold`, `lengkapi`. Bila ada artikel gold yang luput, perluas kueri dan ulangi, paling banyak tiga putaran. Bila masih luput, tulis sebagai keterbatasan.
2. Bila korpus lebih dari 300 rekaman, sebutkan jumlahnya dan tawarkan mempersempit topik. Jangan menyaring sebagian lalu diam.
3. `saring`, lalu baca **setiap** judul dan abstrak, sekitar 25 sekali baca. Tulis usulan beserta kutipannya. Jangan memutuskan lewat pencarian kata kunci.
4. `usulan`, lalu `mode ai`. Rekaman ragu ikut masuk.
5. `bola-salju`, lalu gabung dan saring hasilnya. Bila dilewati, tulis jumlahnya sebagai keterbatasan.
6. `uji-buta`, lalu serahkan lembarnya kepada pengguna.

`mode ai` memakai usulan sebagai keputusan sementara. Semua keluaran mendapat cap PENDAHULUAN sampai orang mengisi kolom penyaring. Jangan menghapus cap itu, dan jangan mengisi kolom penyaring.

## Titik persetujuan 2: penyaringan

Serahkan `saringan.xlsx`. Tunjukkan jumlah masuk dan keluar, semua yang ragu, dan 10 rekaman keluar yang paling dekat dengan batas. Minta pengguna memeriksa, paling sedikit yang ragu dan contoh acak dari yang keluar. Sambil menunggu, lanjutkan Tahap B, karena petanya bisa dibuat ulang.

## Tahap B: peta, ekstraksi, celah

1. `peta` dengan tesaurus, lalu `nama` setelah membaca dokumen inti setiap klaster.
2. Serahkan `vosviewer-dokumen.html` dan `vosviewer-kata.html`. Jalankan `grafik` dan serahkan `peta/hasil/galeri.html`. Bila R tidak ada, coba pasang R beserta bibliometrix bila lingkungannya mengizinkan. Bila tetap tidak bisa, serahkan `analisis.R` dan katakan belum dijalankan.
3. `pilih`, `teks --unduh`, `nilai-teks`, `matriks`, lalu `isi`, termasuk penilaian mutu. Bila teks penuh tidak ada, ekstraksi dari abstrak boleh, tetapi harus disebut di metode dan keterbatasan.
4. `lensa`, lalu `celah` dengan `--silang` dan `--cek`. Uji setiap calon celah dengan mencoba membantahnya.

## Titik persetujuan 3: celah dan arah naskah

Kirim 3 sampai 5 celah. Masing-masing berisi pernyataan, bukti, hasil uji bantahan, dan pertanyaan riset. Sarankan satu yang paling kuat. Tanyakan jurnal tujuan dan bahasanya. Bila tidak ada jawaban, lanjutkan dengan saran sendiri.

## Tahap C: draf

1. `draf`, tulis semua bagian, tambahkan rujukan pendahuluan lewat `rujuk`, lalu `susun`.
2. Telusuri setiap baris PERIKSA dan KOHERENSI. Baca ulang setiap kalimat yang menyitasi, bandingkan dengan abstrak atau teksnya, dan perbaiki yang berlebihan.
3. Bila orang sudah memeriksa penyaringan: `mode orang`, `peta`, `celah`, `susun`. Baca ulang narasinya, karena klaster dan angkanya bisa berubah.

## Laporan akhir

Mulai dari hasilnya, lalu sebutkan dengan jelas: berapa rekaman yang diputuskan AI, berapa teks penuh yang benar-benar dibaca, recall gold, hasil uji buta atau keterangan bahwa belum diisi, basis data yang tidak dicari, dan bagian yang harus diisi penulis. Serahkan ZIP `proyek-slr`. Jangan menyebut naskahnya siap kirim.

## Yang tidak dilakukan

- Membuka atau memanen Scopus, Web of Science, atau situs berbayar lewat peramban atau skrip. Ketentuan Scopus melarang robot dan unduhan otomatis.
- Mengambil PDF dari situs bajakan.
- Mengisi keputusan, kappa, persetujuan etik, atau kontribusi penulis atas nama orang.
- Mengirim naskah ke jurnal.

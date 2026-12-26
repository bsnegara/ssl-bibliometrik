# [TULIS: judul yang menyebut topik, "tinjauan literatur sistematis dan bibliometrik", dan rentang tahun]

## Abstrak

[TULIS: latar, tujuan, metode, hasil, simpulan, paling banyak 250 kata. Angka hanya lewat token.]

**Kata kunci:** [TULIS: 4 sampai 6 kata kunci]

## 1. Pendahuluan

[TULIS: masalah dan mengapa penting, dengan sitasi]

[TULIS: tinjauan sebelumnya pada topik ini dan yang belum mereka jawab. Bila tidak ada di korpus, cari dulu lalu tambahkan lewat rujuk]

[TULIS: pertanyaan penelitian dari protokol]

## 2. Metode

### 2.1 Rancangan

Penelitian ini menggabungkan analisis bibliometrik dan tinjauan sistematis [@Ad5ed2a]. Pelaporannya mengacu pada PRISMA 2020 [@A32b3bf].

### 2.2 Pencarian

Pencarian dilakukan pada {{basis_data}} (Tabel 1). Pencarian menghasilkan {{n_ditemukan}} rekaman; {{n_duplikat}} duplikat dan {{n_kriteria_awal}} rekaman di luar kriteria tahun, bahasa, atau jenis dikeluarkan.

**Tabel 1.** Strategi pencarian

{{tabel.pencarian}}

### 2.3 Penyaringan

[TULIS: kriteria masuk dan keluar dari protokol, siapa yang menyaring, dan bagaimana perbedaan diselesaikan]

Sebanyak {{n_disaring}} rekaman disaring berdasarkan judul dan abstrak, {{n_keluar_judul}} dikeluarkan (Gambar 1).

![Gambar 1. Diagram alur seleksi, mengikuti urutan PRISMA 2020 dengan tambahan tahap pemetaan bibliometrik](prisma.svg)

### 2.4 Analisis bibliometrik

Dokumen dikelompokkan dengan kopling bibliografis [@Aaf67c0] berbobot kosinus dan algoritma Louvain [@A771f54] pada resolusi {{resolusi}}. Modularitasnya {{modularitas}} dan kestabilan antarulangan {{kestabilan}}. Peta tema memakai kemunculan bersama {{n_kata}} kata kunci yang muncul paling sedikit di {{min_kata}} dokumen. [TULIS: sebut VOSviewer Online atau bibliometrix hanya bila hasilnya benar-benar dipakai, dengan sitasi Ab235e0 atau A01b2c1 dan versinya]

### 2.5 Telaah isi

[TULIS: cara memilih artikel, kolom yang diekstrak, dan asal datanya, yaitu teks penuh atau abstrak saja]

### 2.6 Pemakaian AI

[TULIS: alat dan versi, tahap yang dibantu, siapa yang memeriksa, dan caranya. Lihat contoh di metode.md]

## 3. Hasil

### 3.1 Perkembangan bidang

Korpus berisi {{n_dipetakan}} dokumen terbitan {{tahun_awal}} sampai {{tahun_akhir}} dari {{n_sumber}} sumber dan {{n_penulis}} penulis. [TULIS: baca pola pada Gambar 2]

![Gambar 2. Jumlah dokumen per tahun](peta/gambar-1-tahun.svg)

**Tabel 2.** Dokumen yang paling banyak dikutip

{{tabel.sitasi}}

### 3.2 Tema

[TULIS: baca peta tema, termasuk yang naik dan turun]

![Gambar 3. Kelompok kata kunci](peta/gambar-4-kata-kunci.svg)

![Gambar 4. Peta tematik](peta/gambar-5-tematik.svg)

### 3.3 Klaster penelitian

**Tabel 3.** Klaster dokumen

{{tabel.klaster}}

<!-- klaster -->
#### Klaster #c#: {{klaster#c#.nama}}

[TULIS: sintesis klaster #c# ({{klaster#c#.n}} dokumen). Bandingkan temuan antarstudi, jangan mendaftar satu per satu]

<!-- /klaster -->
### 3.4 Hasil telaah isi

[TULIS: jawab setiap pertanyaan penelitian dari matriks ekstraksi]

**Tabel 4.** Ringkasan studi

{{tabel.studi}}

## 4. Pembahasan

### 4.1 Makna temuan

[TULIS: apa yang disepakati, yang bertentangan, dan mengapa]

### 4.2 Celah riset dan agenda

[TULIS: tiap celah memuat pernyataan, bukti angka, dokumen yang mendekati, alasan celah itu penting, dan pertanyaan yang bisa diteliti]

**Tabel 5.** Topik yang jarang diteliti bersama

{{tabel.celah}}

### 4.3 Keterbatasan

[TULIS: basis data yang tidak dicari, jumlah penyaring, teks penuh yang tidak diperoleh, dan batas bibliometrik]

## 5. Simpulan

[TULIS: jawaban langsung atas pertanyaan penelitian]

## Pernyataan

[TULIS: kontribusi penulis, pendanaan, konflik kepentingan, ketersediaan data. Diisi penulis sendiri]

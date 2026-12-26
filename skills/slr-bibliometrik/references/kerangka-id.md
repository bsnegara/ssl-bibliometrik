# [TULIS: judul yang menyebut topik, "tinjauan literatur sistematis dan bibliometrik", dan rentang tahun]

## Abstrak

[TULIS: paling banyak 250 kata, berurutan: latar dan masalah (1 atau 2 kalimat), tujuan, metode (basis data, {{n_dipetakan}} dokumen dipetakan, {{n_ekstraksi}} studi ditelaah), hasil utama tiap pertanyaan dengan angkanya, lalu simpulan dan implikasi. Angka hanya lewat token.]

**Kata kunci:** [TULIS: 4 sampai 6 kata kunci]

## 1. Pendahuluan

[TULIS: paragraf 1, masalah. Mulai dari keadaan yang dihadapi pembaca, sebutkan besarnya masalah dengan sitasi, lalu akibatnya bila dibiarkan.]

[TULIS: paragraf 2, pendekatan. Apa yang sudah dilakukan orang untuk mengatasinya, dari cara lama sampai pendekatan yang ditinjau, dan mengapa pendekatan itu menarik.]

[TULIS: paragraf 3, ketegangan. Tunjukkan hasil yang saling berbeda atau pertanyaan yang belum selesai, dengan paling sedikit dua sitasi yang diperbandingkan.]

[TULIS: paragraf 4, tinjauan sebelumnya. Baca {{tbl.tinjauan}}: apa yang sudah mereka jawab, lalu satu kalimat tegas tentang yang belum terjawab. Itulah alasan artikel ini ada.]

**{{tbl.tinjauan}}.** Tinjauan sebelumnya dan yang belum dijawab

{{tabel.tinjauan}}

[TULIS: paragraf 5, tujuan dan kontribusi. Sebutkan 2 atau 3 kontribusi yang benar-benar ada di bagian Hasil dan Pembahasan.]

Tinjauan ini menjawab pertanyaan penelitian pada {{tbl.pertanyaan}}. [TULIS: satu atau dua kalimat yang menjelaskan mengapa urutannya demikian, misalnya dari bentuk bidang, rancangan, kinerja, sampai celah.]

**{{tbl.pertanyaan}}.** Pertanyaan penelitian, analisis, dan alat

{{tabel.pertanyaan}}

## 2. Latar Belakang Konsep

[TULIS: 2 sampai 4 paragraf. Definisikan istilah inti pada topik ini, taksonomi atau jenis pendekatannya, dan ukuran atau data yang lazim dipakai. Pembaca harus bisa memahami tabel di bagian Hasil setelah membaca bagian ini. Jangan melaporkan temuan korpus di sini.]

## 3. Metode

### 3.1 Rancangan

Penelitian ini menggabungkan analisis bibliometrik dan tinjauan sistematis [@Ad5ed2a]. Pelaporannya mengacu pada PRISMA 2020 [@A32b3bf]. {{gbr.alur}} merangkum tahapnya: analisis bibliometrik menunjukkan bentuk bidang, telaah isi menjawab pertanyaan tentang rancangan dan kinerja, dan keduanya dipertemukan untuk merumuskan celah riset.

![{{gbr.alur}}. Alur penelitian](gambar:alur)

### 3.2 PICOC dan strategi pencarian

Ruang lingkup dirumuskan dengan PICOC ({{tbl.picoc}}). Kueri disusun hanya dari Population, Intervention, dan Context. Comparison dan Outcome dipakai saat menyaring dan mengekstrak, karena abstrak sering tidak menyebutnya sehingga artikel yang relevan bisa luput.

**{{tbl.picoc}}.** PICOC dan istilah pencarian

{{tabel.picoc}}

Pencarian dilakukan pada {{basis_data}} tanggal {{tanggal_cari}} ({{tbl.pencarian}}). [TULIS: alasan memilih basis data dan rentang tahun ini, serta basis data yang tidak dicari.] Versi kueri untuk basis data lain ada di Lampiran A.

**{{tbl.pencarian}}.** Pencarian yang dijalankan

{{tabel.pencarian}}

Kelengkapan kueri diuji dengan {{gold_total}} artikel acuan yang dipilih sebelum kueri dijalankan. Kueri menangkap {{gold_dapat}} di antaranya ({{tbl.gold}}), dan {{rasio_kueri}} rekaman yang disaring lolos ke tahap berikutnya. [TULIS: perubahan kueri yang dilakukan setelah uji ini, bila ada.]

**{{tbl.gold}}.** Artikel acuan untuk menguji kueri

{{tabel.gold}}

### 3.3 Kriteria kelayakan

{{tbl.kriteria}} memuat kriteria inklusi dan eksklusi. Setiap rekaman yang dikeluarkan diberi satu kode. [TULIS: jelaskan kriteria yang paling sering menimbulkan ragu dan cara memutuskannya.]

**{{tbl.kriteria}}.** Kriteria inklusi dan eksklusi

{{tabel.kriteria}}

### 3.4 Penyaringan

Pencarian menghasilkan {{n_ditemukan}} rekaman. Setelah {{n_duplikat}} duplikat dan {{n_kriteria_awal}} rekaman di luar batas tahun, bahasa, atau jenis dokumen dikeluarkan, {{n_disaring}} rekaman disaring berdasarkan judul dan abstrak, dan {{n_keluar_judul}} di antaranya dikeluarkan ({{gbr.prisma}}). [TULIS: siapa yang menyaring, berapa orang, bagaimana perbedaan diselesaikan, dan kappa bila ada. Bila uji buta sudah dijalankan, laporkan buta_n, buta_sama, dan buta_kappa; bila belum, katakan belum.]

![{{gbr.prisma}}. Seleksi studi, mengikuti urutan PRISMA 2020 dengan tambahan tahap pemetaan bibliometrik](gambar:prisma)

Teks penuh dicari untuk {{n_dicari}} dokumen. Sebanyak {{n_tak_dapat}} tidak diperoleh, {{n_dinilai}} dinilai kelayakannya, {{n_keluar_penuh}} dikeluarkan, dan {{n_masuk}} masuk ke telaah isi. [TULIS: dari mana teks penuh diperoleh dan apa akibatnya bagi keterwakilan studi.]

### 3.5 Analisis bibliometrik

Dokumen dikelompokkan dengan kopling bibliografis [@Aaf67c0] berbobot kosinus dan algoritma Louvain [@A771f54]. Peta kata kunci memakai kemunculan bersama {{n_kata}} kata kunci yang muncul paling sedikit di {{min_kata}} dokumen. [TULIS: sebut bibliometrix (A01b2c1) beserta {{versi_bibliometrix}} dan VOSviewer Online (Ab235e0) hanya bila hasilnya dipakai. Untuk VOSviewer, sebutkan bahwa tata letaknya dari VOSviewer dan klasternya dari algoritma Louvain di atas. Jelaskan juga asal kata kuncinya dan cara menyatukan sinonim.] Pengaturan setiap analisis tercantum pada {{tbl.pengaturan}}.

**{{tbl.pengaturan}}.** Pengaturan analisis

{{tabel.pengaturan}}

<!-- lensa -->
Untuk menguji celah, dipakai pula lensa tema, yaitu pola kata yang menandai apakah judul, abstrak, atau kata kunci sebuah dokumen menyebut tema tertentu. Irisan antarlensa dibandingkan dengan jumlah yang diperkirakan bila kedua tema tidak berhubungan. Pola lengkapnya ada di Lampiran B. [TULIS: alasan memilih lensa ini, dikaitkan dengan pertanyaan penelitian.]

<!-- /lensa -->
### 3.6 Ekstraksi dan penilaian mutu

[TULIS: kolom yang diekstrak dan pertanyaan yang dijawabnya, siapa yang mengekstrak, serta asal datanya: {{n_teks}} studi dari teks penuh dan {{n_abstrak}} dari abstrak saja.] Mutu setiap studi dinilai dengan butir pada {{tbl.mutu_butir}}: satu bila terpenuhi, setengah bila sebagian, dan nol bila tidak. Studi dengan skor di bawah separuh tetap dilaporkan, tetapi ditandai.

**{{tbl.mutu_butir}}.** Butir penilaian mutu

{{tabel.mutu_butir}}

### 3.7 Pemakaian AI

[TULIS: alat dan versi, tahap yang dibantu, siapa yang memeriksa, dan caranya. Lihat contoh di metode.md]

## 4. Hasil

[TULIS: satu paragraf pembuka yang menyebut urutan bagian ini menurut pertanyaan penelitian.]

### 4.1 #q1#: perkembangan dan struktur bidang

#### Perkembangan publikasi dan sumber

Korpus berisi {{n_dipetakan}} dokumen terbitan {{tahun_awal}} sampai {{tahun_akhir}} dari {{n_sumber}} sumber, {{n_penulis}} penulis, dan {{n_negara}} negara. [TULIS: baca pola pada {{gbr.produksi-tahunan}}. Sebut tahun yang belum lengkap.]

![{{gbr.produksi-tahunan}}. Dokumen per tahun](gambar:produksi-tahunan)

[TULIS: di mana bidang ini terbit. Baca {{gbr.sumber-teratas}} dan zona Bradford pada {{gbr.bradford}}: terpusat atau tersebar, dan apa artinya bagi pencarian.]

![{{gbr.sumber-teratas}}. Sumber dengan dokumen terbanyak](gambar:sumber-teratas)

![{{gbr.bradford}}. Zona Bradford](gambar:bradford)

[TULIS: siapa dan dari mana. Baca {{gbr.negara-scp-mcp}} dan {{gbr.vosviewer-negara}}; {{persen_lintas_negara}} dokumen yang negaranya tercatat ditulis lintas negara.]

![{{gbr.negara-scp-mcp}}. Negara penulis pertama, menurut kerja sama satu negara (SCP) dan lintas negara (MCP)](gambar:negara-scp-mcp)

![{{gbr.vosviewer-negara}}. Jaringan kolaborasi negara, ditampilkan dengan VOSviewer Online](gambar:vosviewer-negara)

#### Dokumen dan rujukan yang menjadi dasar

[TULIS: baca {{tbl.sitasi}}. Dokumen mana yang paling banyak dikutip, dan apa sumbangannya bagi bidang ini?]

[TULIS: bandingkan dengan sitasi di dalam korpus pada {{gbr.historiograf}}. Dokumen mana yang benar-benar membentuk bidang ini, bukan hanya banyak dikutip dari luar?]

**{{tbl.sitasi}}.** Dokumen yang paling banyak dikutip

{{tabel.sitasi}}

![{{gbr.historiograf}}. Historiograf sitasi di dalam korpus](gambar:historiograf)

[TULIS: baca {{gbr.vosviewer-ko-sitasi}}: kelompok rujukan apa yang dipakai bersama, dan tradisi mana yang masih terpisah.]

![{{gbr.vosviewer-ko-sitasi}}. Jaringan ko-sitasi rujukan, ditampilkan dengan VOSviewer Online](gambar:vosviewer-ko-sitasi)

#### Tema dan pergeserannya

[TULIS: baca jaringan kata kunci pada {{gbr.vosviewer-kata}} dan peta tematik pada {{gbr.peta-tematik}}. Tema mana yang menjadi motor, dasar, khusus, atau baru muncul?]

![{{gbr.vosviewer-kata}}. Jaringan kemunculan bersama kata kunci, ditampilkan dengan VOSviewer Online](gambar:vosviewer-kata)

![{{gbr.peta-tematik}}. Peta tematik](gambar:peta-tematik)

[TULIS: apa yang naik dan turun. Hubungkan {{gbr.tren-topik}}, {{gbr.burst}}, dan {{gbr.evolusi-tema}}. Sebut angkanya dari celah-bukti.md atau dari berkas hasil.]

![{{gbr.tren-topik}}. Tren topik](gambar:tren-topik)

![{{gbr.burst}}. Lonjakan kata kunci menurut algoritma Kleinberg](gambar:burst)

![{{gbr.evolusi-tema}}. Evolusi tema antarperiode](gambar:evolusi-tema)

#### Klaster penelitian

Kopling bibliografis menghasilkan {{n_klaster}} klaster ({{tbl.klaster}}) dengan modularitas {{modularitas}} dan kestabilan antarulangan {{kestabilan}}; {{n_tanpa_klaster}} dokumen tidak masuk klaster mana pun. [TULIS: apa arti kedua angka itu. Modularitas di bawah 0,3 berarti batas antarklaster kabur dan pembacaannya bersifat penjajakan.]

**{{tbl.klaster}}.** Klaster dokumen

{{tabel.klaster}}

[TULIS: baca {{gbr.vosviewer-dokumen}}. Klaster mana yang berdekatan atau bertumpuk, dokumen mana yang menjadi penghubung, dan mana yang terpencil? Kedekatan berarti rujukannya mirip, bukan mutunya setara.]

![{{gbr.vosviewer-dokumen}}. Peta kopling bibliografis, ditampilkan dengan VOSviewer Online. Warna menunjukkan klaster pada {{tbl.klaster}}, dan ukuran lingkaran menunjukkan sitasi ternormalisasi](gambar:vosviewer-dokumen)

<!-- klaster -->
**Klaster #c#: {{klaster#c#.nama}}.** [TULIS: sintesis klaster #c# ({{klaster#c#.n}} dokumen). Apa pertanyaan bersama klaster ini, apa yang disepakati, dan di mana studinya berbeda. Bandingkan antarstudi, jangan mendaftar satu per satu.]

<!-- /klaster -->
### 4.2 Karakteristik dan mutu studi yang ditelaah

[TULIS: gambaran {{n_ekstraksi}} studi pada {{tbl.studi}}: bidang, data uji, dan jenis pendekatannya. Untuk menampilkan sebaran sebuah kolom ekstraksi, pakai tabel.sebaran_namakolom.]

**{{tbl.studi}}.** Ringkasan studi yang ditelaah

{{tabel.studi}}

Rata-rata skor mutu {{mutu_n}} studi adalah {{mutu_rata}} dari {{mutu_maks}}, dengan {{mutu_rendah}} studi di bawah separuh skor ({{gbr.mutu}}; rincian per studi pada {{tbl.mutu}} di Lampiran C). [TULIS: butir yang paling lemah dan akibatnya terhadap kepercayaan pada hasil berikutnya.]

![{{gbr.mutu}}. Penilaian mutu menurut butir](gambar:mutu)

<!-- pertanyaan -->
### 4.#i# #q#: [TULIS: pokok pertanyaan ini dalam beberapa kata]

[TULIS: jawaban langsung #q# dalam satu atau dua kalimat, lalu buktinya. Setiap paragraf membahas satu pola yang membandingkan beberapa studi dan menjelaskan mengapa hasilnya berbeda. Kolom ekstraksi berisi angka atau persen otomatis punya gambar rentang-namakolom.]

<!-- /pertanyaan -->
### 4.#in# #qn#: bukti untuk celah riset

<!-- lensa -->
[TULIS: baca {{tbl.lensa}} dan {{gbr.lensa}}. Lensa mana yang jarang, dan irisan mana yang jauh di bawah perkiraan? Lensa yang jarang bukan otomatis celah; sebutkan yang memang tidak perlu bertemu.]

**{{tbl.lensa}}.** Lensa tema dan irisannya

{{tabel.lensa}}

![{{gbr.lensa}}. Irisan lensa tema](gambar:lensa)

<!-- /lensa -->
[TULIS: pasangan topik pada {{tbl.celah}}, sel kosong dari tabel silang, dan hasil uji bantahan di OpenAlex (token cek1, cek2, dan seterusnya).]

**{{tbl.celah}}.** Topik yang jarang diteliti bersama

{{tabel.celah}}

## 5. Pembahasan

### 5.1 Makna temuan

[TULIS: paragraf pertama menjawab #qs# dalam satu alur, bukan mengulang angka. Paragraf berikutnya menjelaskan mengapa hasilnya demikian, di mana studi bertentangan, dan bagaimana temuan ini dibanding tinjauan pada {{tbl.tinjauan}}.]

### 5.2 Celah riset dan agenda

[TULIS: satu paragraf pengantar yang menjelaskan hubungan antarcelah. Celah berikutnya sebaiknya bertumpu pada celah sebelumnya.]

**G1. [TULIS: nama celah].** [TULIS: pernyataan celah, lalu paling sedikit dua bukti dari jenis berbeda (angka peta, irisan lensa, atau teks penuh), studi terdekat yang sudah ada, alasan celah ini penting, dan satu pertanyaan yang bisa diteliti.]

**G2. [TULIS: nama celah].** [TULIS: susunan yang sama, dan jelaskan kaitannya dengan G1.]

**G3. [TULIS: nama celah].** [TULIS: susunan yang sama, dan jelaskan kaitannya dengan G2.]

[TULIS: agenda riset berupa daftar bernomor, setiap butir menunjuk celah yang dijawabnya.]

### 5.3 Implikasi praktis

[TULIS: apa yang sebaiknya dilakukan pembaca sekarang, ditujukan ke kelompok yang jelas. Setiap saran harus bertumpu pada temuan di bagian Hasil.]

### 5.4 Keterbatasan

[TULIS: ancaman pada pencarian (basis data, bahasa, artikel yang luput), penyaringan (siapa yang memutuskan), telaah isi ({{n_tak_dapat}} teks penuh tidak diperoleh), dan bibliometrik. Untuk masing-masing, sebutkan arah pengaruhnya terhadap simpulan.]

## 6. Simpulan

[TULIS: satu paragraf yang menjawab #qs# berurutan, lalu satu paragraf tentang celah yang paling mendesak dan apa yang berubah bila celah itu terjawab. Tidak ada angka atau sitasi yang belum muncul sebelumnya.]

## Pernyataan

**Kontribusi penulis:** [TULIS: diisi penulis]

**Pendanaan:** [TULIS: diisi penulis]

**Konflik kepentingan:** [TULIS: diisi penulis]

**Ketersediaan data:** [TULIS: tempat korpus, lembar penyaringan, matriks ekstraksi, dan skrip bisa diakses]

**Pemakaian AI:** Lihat bagian 3.7. [TULIS: pernyataan tanggung jawab penulis, sesuai ketentuan jurnal]

## Lampiran

### Lampiran A. Kueri untuk setiap basis data

{{tbl.kueri}} memuat kueri yang setara untuk basis data lain. Yang benar-benar dijalankan hanya yang tercantum pada {{tbl.pencarian}}.

**{{tbl.kueri}}.** Kueri untuk setiap basis data

{{tabel.kueri}}

<!-- lensa -->
### Lampiran B. Pola lensa tema

Pola pada {{tbl.pola}} dicocokkan tanpa membedakan huruf besar dan kecil.

**{{tbl.pola}}.** Pola kata setiap lensa

{{tabel.pola_lensa}}

<!-- /lensa -->
### Lampiran C. Penilaian mutu setiap studi

Tanda * pada {{tbl.mutu}} menunjukkan skor di bawah separuh.

**{{tbl.mutu}}.** Skor mutu setiap studi

{{tabel.mutu}}

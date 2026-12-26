# Menyusun rancangan dan protokol

Isi `rancangan.json`, lalu jalankan `rancang rancangan.json`. Perintah itu memeriksa kelengkapannya, menulis `protokol.md`, dan menyusun kueri untuk OpenAlex, Scopus, Web of Science, PubMed, dan IEEE Xplore. Tabel PICOC, pertanyaan, kriteria, dan mutu di naskah diambil dari berkas yang sama. Tulis isinya dalam bahasa naskah.

```json
{
 "judul": "Judul sementara",
 "disetujui": "",
 "pertanyaan": [
  {"kode": "PP1", "teks": "Bagaimana bidang ini berkembang dan apa struktur intelektualnya?", "jenis": "bibliometrik",
   "analisis": "Produksi tahunan, sumber, negara, kopling, ko-sitasi, kata kunci", "alat": "Skrip Python, bibliometrix di R"},
  {"kode": "PP2", "teks": "Bagaimana ... dirancang?", "jenis": "telaah isi", "analisis": "Sintesis naratif", "alat": "Matriks ekstraksi"},
  {"kode": "PP3", "teks": "Seberapa baik hasilnya, dan apa yang memengaruhinya?", "jenis": "telaah isi", "analisis": "Perbandingan ukuran utama", "alat": "Matriks ekstraksi"},
  {"kode": "PP4", "teks": "Apa celah riset dan agenda berikutnya?", "jenis": "bibliometrik dan telaah isi", "analisis": "Irisan lensa, pasangan topik", "alat": "Skrip Python, OpenAlex"}
 ],
 "picoc": {
  "population": {"isi": "Siapa atau apa yang diteliti", "istilah": ["istilah 1", "sinonim 1"]},
  "intervention": {"isi": "Pendekatan yang ditinjau", "istilah": ["istilah 2", "sinonim 2"]},
  "comparison": {"isi": "Pembandingnya"},
  "outcome": {"isi": "Ukuran hasilnya"},
  "context": {"isi": "Tahap, tempat, atau situasinya", "istilah": ["istilah 3", "sinonim 3"]}
 },
 "kriteria": [
  {"aspek": "Topik", "masuk": "...", "keluar": "...", "kode": "E1", "tahap": "judul-abstrak dan teks penuh"},
  {"aspek": "Bukti", "masuk": "...", "keluar": "...", "kode": "E2", "tahap": "judul-abstrak dan teks penuh"},
  {"aspek": "Luaran", "masuk": "...", "keluar": "...", "kode": "E3", "tahap": "teks penuh"}
 ],
 "tahun": [2018, 2026],
 "bahasa": ["en", "id"],
 "jenis": ["article", "review", "conference-paper"],
 "mutu": [
  {"kode": "QA1", "teks": "Tujuan dan pembandingnya jelas"},
  {"kode": "QA2", "teks": "Data dan cara kerjanya dilaporkan sehingga bisa diulang"}
 ],
 "lensa": [
  {"kode": "L1", "nama": "Nama tema", "pola": "kata\\w*|frasa lain"},
  {"kode": "L2", "nama": "Tema kedua", "pola": "pola kedua"}
 ],
 "tinjauan": [
  {"doi": "10.xxxx/yyyy", "cakupan": "Yang sudah dijawab tinjauan ini", "celah": "Yang belum dijawab"}
 ]
}
```

## Mengisi setiap bagian

- **Pertanyaan.** Pertanyaan pertama dijawab oleh peta, yang terakhir oleh celah, dan yang di tengah oleh telaah isi. Naskah mendapat satu subbagian Hasil untuk setiap pertanyaan.
- **PICOC.** Kelimanya wajib diisi. `istilah` hanya untuk Population, Intervention, dan Context, karena hanya ketiganya yang masuk kueri. Pembanding dan luaran sering tidak disebut di abstrak, jadi memasukkannya ke kueri membuat artikel relevan luput. Keduanya dipakai saat menyaring dan mengekstrak.
- **Kriteria.** Setiap baris berpasangan masuk dan keluar dengan satu kode. Kriterianya harus bisa diputuskan dari teks, bukan dari penilaian mutu. `tahap` menjelaskan kapan kriteria itu diterapkan.
- **Mutu.** 4 sampai 8 butir yang cocok dengan jenis studinya, dinilai 1, 0.5, atau 0. Studi di bawah separuh skor tetap dilaporkan dan ditandai. Daftar periksa JBI, CASP, atau MMAT bisa menjadi sumber butirnya.
- **Lensa.** 4 sampai 8 tema yang irisannya ingin diuji, ditulis sebagai pola regex. Pilih sebelum melihat hasilnya, dan baca beberapa dokumen yang tertangkap untuk memastikan polanya tepat.
- **Tinjauan.** Cari tinjauan terdahulu lebih dulu. Baca paling sedikit abstraknya sebelum menulis cakupan dan celahnya.

## Yang ditulis sendiri

Yang berikut tidak ada di rancangan, jadi catat di naskah atau di bagian Penyimpangan: siapa penyaring 1, penyaring 2, dan penengah; artikel gold yang dipilih sebelum kueri diuji; pemeriksa keluaran AI. Pertimbangkan mendaftarkan protokol di OSF sebelum penyaringan dimulai.

Bila rancangan berubah setelah data terkumpul, `rancang` memberi peringatan. Tulis tanggal, perubahan, dan alasannya di tabel "Penyimpangan dari protokol" pada `protokol.md`; tabel itu dipertahankan bila `rancang` dijalankan lagi.

#!/usr/bin/env python3
"""SLR + bibliometrik. Hanya butuh Python 3.9+.

Urutan: rancang -> cari / gabung -> gold -> saring -> usulan -> peta -> grafik -> lensa -> pilih -> teks -> nilai-teks -> matriks -> isi
        -> celah -> draf -> susun
Tidak yakin sampai mana? Jalankan: status
Bantuan: python slr.py <perintah> -h
"""
import argparse, base64, csv, datetime, json, math, os, random, re, shutil, subprocess, sys
from collections import Counter, defaultdict
from html import escape

import celah as cl
import gambar, grafik, impor, jaringan, naskah, sambung, xlsx_mini
from impor import KOLOM, PISAH_REF, kunci, kunci_referensi

SARING = ['id', 'judul', 'abstrak', 'tahun', 'sumber', 'doi', 'kata_kunci', 'usulan_ai', 'dasar_ai', 'kode_ai', 'penyaring_1',
          'penyaring_2', 'keputusan_akhir', 'alasan', 'teks_ai', 'alasan_teks_ai', 'dasar_teks_ai', 'teks_penuh', 'alasan_teks_penuh', 'catatan']
ISIAN = SARING[7:]
MATRIKS = ['id', 'klaster', 'penulis', 'tahun', 'judul', 'doi']


class Galat(Exception):
    pass


# ---------- berkas proyek ----------
class Proyek:
    def __init__(self, folder):
        self.f = folder
        self.data = {}
        if os.path.exists(self.p('proyek.json')):
            self.data = json.load(open(self.p('proyek.json'), encoding='utf-8'))

    def p(self, *n):
        return os.path.join(self.f, *n)

    def simpan(self, aksi, catatan):
        os.makedirs(self.f, exist_ok=True)
        with open(self.p('proyek.json'), 'w', encoding='utf-8') as b:
            json.dump(self.data, b, ensure_ascii=False, indent=1)
        baru = not os.path.exists(self.p('log.csv'))
        with open(self.p('log.csv'), 'a', newline='', encoding='utf-8-sig' if baru else 'utf-8') as b:
            w = csv.writer(b)
            if baru:
                w.writerow(['waktu', 'perintah', 'catatan'])
            w.writerow([datetime.datetime.now().isoformat(' ', 'seconds'), aksi, catatan])

    def korpus(self, wajib=True):
        if not os.path.exists(self.p('korpus.csv')):
            if wajib:
                raise Galat('korpus.csv belum ada. Jalankan perintah gabung lebih dulu.')
            return []
        return baca_csv(self.p('korpus.csv'))

    def saringan(self, wajib=True):
        if not os.path.exists(self.p('saringan.xlsx')):
            if wajib:
                raise Galat('saringan.xlsx belum ada. Jalankan perintah saring lebih dulu.')
            return []
        b = xlsx_mini.baca(self.p('saringan.xlsx'))
        if not any(x.get('penyaring_2') for x in b):        # satu penyaring: keputusannya langsung berlaku
            for x in b:
                x['tunggal'] = '1'
        if self.data.get('mode') == 'ai':
            for x in b:
                x['ai'] = '1'
        return b


def baca_json(path):
    return json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}


def baca_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as b:
        return list(csv.DictReader(b))


def tulis_csv(path, kepala, baris):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8-sig') as b:
        w = csv.writer(b)
        w.writerow(kepala)
        w.writerows([r.get(k, '') for k in kepala] if isinstance(r, dict) else r for r in baris)


def tulis_teks(path, s):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as b:
        b.write(s)


def cadangkan(path):
    if os.path.exists(path):
        shutil.copy(path, re.sub(r'(\.\w+)$', r'.cadangan\1', path))


def bagi(s):
    return [x.strip() for x in (s or '').split(';') if x.strip()]


# ---------- rancangan: PICOC, kriteria, kueri ----------
ASPEK = ('population', 'intervention', 'comparison', 'outcome', 'context')
KUERI = ('population', 'intervention', 'context')


def susun_kueri(r):
    """Kueri hanya dari P, I, dan C (konteks). Pembanding dan luaran dipakai saat menyaring dan mengekstrak."""
    k = lambda s: f'"{s}"' if re.search(r'[\s\-]', s) else s
    gb = lambda x: '(' + ' OR '.join(k(s) for s in r['picoc'][x]['istilah']) + ')'
    dasar = ' AND '.join(gb(x) for x in KUERI)
    pm = ' AND '.join('(' + ' OR '.join(f'{k(s)}[tiab]' for s in r['picoc'][x]['istilah']) + ')' for x in KUERI)
    ie = ' AND '.join('(' + ' OR '.join(f'"All Metadata":{k(s)}' for s in r['picoc'][x]['istilah']) + ')' for x in KUERI)
    lo, hi = r['tahun']
    return {'OpenAlex': dasar, 'Scopus': f'TITLE-ABS-KEY({dasar}) AND PUBYEAR > {lo - 1} AND PUBYEAR < {hi + 1}',
            'Web of Science': f'TS=({dasar}) AND PY=({lo}-{hi})',
            'PubMed': f'{pm} AND {lo}:{hi}[dp]', 'IEEE Xplore': ie}


def rancang(p, a):
    """Membaca rancangan.json: pertanyaan, PICOC, kriteria, mutu. Menulis protokol.md dan kueri.md."""
    r = json.load(open(a.berkas, encoding='utf-8'))
    salah = [f'picoc.{x} belum diisi' for x in ASPEK if not r.get('picoc', {}).get(x, {}).get('isi')]
    salah += [f'picoc.{x}.istilah perlu paling sedikit dua istilah' for x in KUERI
              if len(r.get('picoc', {}).get(x, {}).get('istilah') or []) < 2]
    salah += [f'{x} belum diisi' for x in ('judul', 'pertanyaan', 'kriteria', 'tahun', 'bahasa', 'jenis') if not r.get(x)]
    salah += [f'kriteria "{k.get("aspek")}" perlu masuk, keluar, dan kode' for k in r.get('kriteria', [])
              if not (k.get('masuk') and k.get('keluar') and k.get('kode'))]
    for x in r.get('lensa', []):
        try:
            re.compile(x['pola'], re.I)
        except (KeyError, re.error) as e:
            salah.append(f'lensa {x.get("kode")}: pola tidak sah ({e})')
    kd = [k.get('kode') for k in r.get('kriteria', [])]
    if len(set(kd)) < len(kd):
        salah.append('kode kriteria ada yang sama')
    if salah:
        raise Galat('Rancangan belum lengkap: ' + '; '.join(salah))
    if p.data.get('rancangan') and p.data['rancangan'] != r and p.data.get('korpus'):
        print('PERHATIAN: rancangan berubah setelah data terkumpul. Catat alasannya di bagian Penyimpangan.')
    q = susun_kueri(r)
    p.data['rancangan'], p.data['kueri'] = r, q
    N = {'population': 'Population (populasi)', 'intervention': 'Intervention (intervensi)',
         'comparison': 'Comparison (pembanding)', 'outcome': 'Outcome (luaran)', 'context': 'Context (konteks)'}
    b = [f'# Protokol: {r["judul"]}', '', f'**Disetujui:** {r.get("disetujui") or "belum"}', '',
         '## 1. Pertanyaan penelitian', '', '| Kode | Pertanyaan | Dijawab lewat | Analisis | Alat |', '| --- | --- | --- | --- | --- |']
    b += [f'| {x["kode"]} | {x["teks"]} | {x.get("jenis", "")} | {x.get("analisis", "")} | {x.get("alat", "")} |' for x in r['pertanyaan']]
    if r.get('tinjauan'):
        b += ['', '**Tinjauan yang sudah ada**', '', '| DOI | Cakupan | Yang belum dijawab |', '| --- | --- | --- |']
        b += [f'| {x["doi"]} | {x["cakupan"]} | {x["celah"]} |' for x in r['tinjauan']]
    b += ['', '## 2. PICOC', '', '| Unsur | Uraian | Istilah pencarian |', '| --- | --- | --- |']
    b += [f'| {N[x]} | {r["picoc"][x]["isi"]} | '
          f'{", ".join(r["picoc"][x].get("istilah", [])) if x in KUERI else "tidak dipakai dalam kueri"} |' for x in ASPEK]
    b += ['', '## 3. Kriteria', '', '| Aspek | Inklusi | Eksklusi | Kode | Tahap |', '| --- | --- | --- | --- | --- |']
    b += [f'| {k["aspek"]} | {k["masuk"]} | {k["keluar"]} | {k["kode"]} | {k.get("tahap", "semua")} |' for k in r['kriteria']]
    b += ['', '## 4. Kueri', '', 'Disusun dari P, I, dan konteks. Pembanding dan luaran sengaja tidak dimasukkan, karena '
          'abstrak sering tidak menyebutnya dan artikel relevan bisa luput.', '']
    b += [f'**{x}**\n\n    {y}\n' for x, y in q.items()]
    b += ['## 5. Penilaian mutu', '', 'Nilai 1 (ya), 0.5 (sebagian), 0 (tidak).', '']
    b += [f'- {x["kode"]}: {x["teks"]}' for x in r.get('mutu', [])] or ['Belum ditentukan.']
    if r.get('lensa'):
        b += ['', '**Lensa tema** (pola kata pada judul, abstrak, dan kata kunci)', '']
        b += [f'- {x["kode"]} {x["nama"]}: `{x["pola"]}`' for x in r['lensa']]
    b += ['', '## 6. Penyimpangan dari protokol', '', '| Tanggal | Perubahan | Alasan |', '| --- | --- | --- |']
    f, lama = p.p('protokol.md'), ''
    if os.path.exists(f):
        lama = open(f, encoding='utf-8').read().partition('| Tanggal | Perubahan | Alasan |\n| --- | --- | --- |')[2]
        cadangkan(f)
    tulis_teks(f, '\n'.join(b) + (lama or '\n'))
    p.simpan('rancang', r['judul'])
    print(f'{f}: {len(r["pertanyaan"])} pertanyaan, {len(r["kriteria"])} kriteria, {len(r.get("mutu", []))} butir mutu')
    for x, y in q.items():
        print(f'{x}: {y}')


# ---------- mencari dan menggabung ----------
def cari(p, a):
    rc = p.data.get('rancangan')
    if not a.kueri and not rc:
        raise Galat('Tulis kuerinya, atau jalankan rancang lebih dulu supaya kueri disusun dari PICOC.')
    a.kueri = a.kueri or p.data['kueri']['OpenAlex']
    th = rc['tahun'] if rc else [datetime.date.today().year - 10, datetime.date.today().year]
    a.dari, a.sampai = a.dari or th[0], a.sampai or th[1]
    r, total = impor.cari_openalex(a.kueri, a.dari, a.sampai, min(a.maks, 10000))
    if total and not r:
        raise Galat(f'Ada {total} rekaman, lebih dari batas {a.maks}. Persempit kueri, atau naikkan --maks. '
                    'Tidak ada yang disimpan, supaya korpus tidak terpotong diam-diam.')
    if not r:
        raise Galat('Tidak ada rekaman untuk kueri ini.')
    n = 1
    while os.path.exists(p.p('mentah', f'openalex-{n}.csv')):
        n += 1
    f = p.p('mentah', f'openalex-{n}.csv')
    tulis_csv(f, KOLOM, r)
    tgl = datetime.date.today().isoformat()
    p.data.setdefault('pencarian', []).append(
        {'tanggal': tgl, 'basis': 'OpenAlex', 'kueri': a.kueri, 'dari': a.dari, 'sampai': a.sampai,
         'jumlah': len(r), 'berkas': os.path.basename(f)})
    p.simpan('cari', f'OpenAlex, {a.kueri}, {a.dari}-{a.sampai}: {len(r)}')
    print(f'{len(r)} rekaman dari OpenAlex disimpan di {f}')
    if len(r) < 150 or len(r) > 2000:
        print('PERHATIAN: ' + ('hasilnya sedikit. Periksa sinonim Population, Intervention, dan Context sebelum lanjut.' if len(r) < 150
                               else 'hasilnya banyak untuk disaring. Pertimbangkan mempersempit Context atau rentang tahun.')
              + ' Patokan praktis: 150 sampai 2.000 rekaman.')
    if len(r) < total:
        print(f'PERHATIAN: OpenAlex melaporkan {total}; {total - len(r)} tidak berjudul atau tidak terkirim.')


def bola_salju(p, a):
    """Satu putaran bola salju dari dokumen yang lolos penyaringan; hasil baru digabung dan disaring seperti yang lain."""
    rc, kor = p.data.get('rancangan'), p.korpus()
    if not rc:
        raise Galat('Jalankan rancang lebih dulu; bola salju memakai istilah Population dan Intervention sebagai pembatas.')
    masuk = {i for i, b in ((b['id'], b) for b in p.saringan()) if putusan(b) == 'I'}
    inti = {r['id_openalex'] for r in kor if r['id'] in masuk and r['id_openalex']}
    if not inti:
        raise Galat('Belum ada dokumen yang lolos penyaringan dan punya id OpenAlex. Jalankan lengkapi lebih dulu.')
    f = Counter(x for r in kor if r['id'] in masuk for x in set(r['ref_openalex'].split(PISAH_REF)) if x)
    rujukan = {x for x, n in f.items() if n >= a.min} - {r['id_openalex'] for r in kor}
    gb = lambda x: '(' + ' OR '.join(f'"{s}"' for s in rc['picoc'][x]['istilah']) + ')'
    q = ' AND '.join(gb(x) for x in ('population', 'intervention'))
    h = impor.bola_salju(inti, rujukan, q, *rc['tahun'])
    # yang sudah pernah ditemukan, termasuk yang keluar karena batas awal, tidak dihitung baru
    ada = {(kunci(r['judul']), r['tahun']) for r in kor} | {r['doi'] for r in kor if r['doi']}
    for g in os.listdir(p.p('mentah')) if os.path.isdir(p.p('mentah')) else []:
        for r in impor.baca_berkas(p.p('mentah', g))[0]:
            ada |= {(kunci(r['judul']), r['tahun'])} | ({r['doi']} if r['doi'] else set())
    baru = [r for r in h if r['doi'] not in ada and (kunci(r['judul']), r['tahun']) not in ada]
    p.data['bola'] = {'inti': len(inti), 'terkait': len(h), 'baru': len(baru)}
    print(f'Bola salju dari {len(inti)} dokumen: {len(h)} rekaman terkait, {len(baru)} belum pernah ditemukan')
    if not baru:
        p.simpan('bola-salju', f'{len(h)} terkait, 0 baru')
        return
    n = 1
    while os.path.exists(p.p('mentah', f'bola-salju-{n}.csv')):
        n += 1
    f = p.p('mentah', f'bola-salju-{n}.csv')
    tulis_csv(f, KOLOM, baru)
    p.data.setdefault('pencarian', []).append(
        {'tanggal': datetime.date.today().isoformat(), 'basis': 'OpenAlex, bola salju', 'kueri': f'dirujuk atau merujuk {len(inti)} dokumen; {q}',
         'dari': rc['tahun'][0], 'sampai': rc['tahun'][1], 'jumlah': len(baru), 'berkas': os.path.basename(f)})
    p.simpan('bola-salju', f'{len(h)} terkait, {len(baru)} baru')
    print(f'Disimpan di {f}. Ulangi gabung dengan berkas ini, lalu saring dan usulan untuk yang baru.')


def gabung(p, a):
    semua, sumber = [], []
    rc = p.data.get('rancangan') or {}
    if rc:
        a.tahun = a.tahun or '-'.join(map(str, rc['tahun']))
        a.bahasa = a.bahasa or ','.join(rc['bahasa'])
    rapi = lambda s: re.sub(r'[\s\-]+', ' ', s.lower()).strip()
    boleh = [rapi(x) for x in rc.get('jenis', [])] if not a.tanpa_jenis else []
    for f in a.berkas:
        try:
            r, asal = impor.baca_berkas(f)
        except (ValueError, UnicodeError) as e:
            raise Galat(f'{f}: {e}')
        semua += r
        sumber.append([asal, len(r), os.path.basename(f)])
        ada = lambda k: sum(1 for x in r if x[k])
        print(f'{os.path.basename(f)}: {len(r)} rekaman ({asal}); abstrak {ada("abstrak")}, DOI {ada("doi")}, '
              f'kata kunci {ada("kata_kunci") or ada("kata_indeks")}, '
              f'referensi {sum(1 for x in r if x["referensi"] or x["ref_openalex"])}')
    unik, dup, cek = impor.buang_duplikat(semua)
    sebelum, sisa = Counter(), []
    bhs = [impor.BAHASA.get(x.lower(), x.lower()) for x in bagi((a.bahasa or '').replace(',', ';'))]
    lo, hi = (a.tahun.split('-') + [''])[:2] if a.tahun else ('', '')
    hi = hi or lo
    for r in unik:
        jns = r['jenis'].lower()
        if lo and r['tahun'] and not lo <= r['tahun'] <= hi:
            sebelum[f'Di luar tahun {a.tahun}'] += 1
        elif bhs and r['bahasa'] and not any(b in r['bahasa'] for b in bhs):
            sebelum['Bahasa lain'] += 1
        elif boleh and jns and not any(b in rapi(jns) for b in boleh):
            sebelum['Jenis dokumen lain'] += 1
        elif any(x.strip().lower() in jns for x in (a.tanpa_jenis or '').split(',') if x.strip()):
            sebelum['Jenis dokumen lain'] += 1
        else:
            sisa.append(r)
    lama = p.korpus(False)
    impor.beri_id(sisa, lama)
    paksa = set(p.data.get('duplikat_manual', [])) | set((a.duplikat or '').replace(' ', '').split(',')) - {''}
    if a.duplikat and not paksa <= {r['id'] for r in sisa}:
        raise Galat('Id tidak ada di korpus: ' + ', '.join(paksa - {r['id'] for r in sisa}))
    cek += impor.mirip(sisa)
    dup += [(r, r, 'ditandai manual') for r in sisa if r['id'] in paksa]
    sisa = [r for r in sisa if r['id'] not in paksa]
    cek = [x for x in cek if not {x[0]['id'], x[1]['id']} & paksa]
    hilang = {r['id'] for r in lama} - {r['id'] for r in sisa} - paksa
    dulu = {r['id']: r for r in lama}
    for r in sisa:                              # hasil perintah lengkapi tidak hilang saat digabung ulang
        for k in ('ref_openalex', 'id_openalex', 'ditarik', 'pdf'):
            r[k] = r[k] or dulu.get(r['id'], {}).get(k, '')
    sisa.sort(key=lambda r: (r['tahun'], r['judul']))
    cadangkan(p.p('korpus.csv'))
    tulis_csv(p.p('korpus.csv'), KOLOM, sisa)
    tulis_csv(p.p('duplikat.csv'), ['status', 'sebab', 'id', 'judul', 'asal', 'doi', 'tahun', 'pasangan_id',
                                    'pasangan_judul', 'pasangan_asal', 'pasangan_doi', 'pasangan_tahun'],
              [[s, c, x['id'], x['judul'], x['asal'], x['doi'], x['tahun'], y['id'], y['judul'], y['asal'], y['doi'], y['tahun']]
               for s, d in (('DIGABUNG', dup), ('PERIKSA', cek)) for x, y, c in d])
    p.data.update(sumber=sumber, duplikat=len(dup), duplikat_manual=sorted(paksa), sebelum=sebelum.most_common(), korpus=len(sisa))
    p.simpan('gabung', f'{len(semua)} masuk, {len(dup)} duplikat, {sum(sebelum.values())} di luar kriteria, '
                       f'{len(sisa)} tersisa')
    print(f'\nTotal {len(semua)}; duplikat {len(dup)}; di luar tahun/bahasa/jenis {sum(sebelum.values())}; '
          f'korpus {len(sisa)}')
    if cek:
        print(f'PERIKSA: {len(cek)} pasangan mirip tidak digabung otomatis. Lihat baris PERIKSA di duplikat.csv.')
    if hilang:
        print(f'PERHATIAN: {len(hilang)} rekaman korpus sebelumnya tidak ada di gabungan ini. Sebutkan semua berkas '
              'mentah setiap kali menjalankan gabung.')
    tarik = [r for r in sisa if r['ditarik'] or re.match(r'\W*retract', r['judul'], re.I)
             or 'retract' in r['jenis'].lower()]
    if tarik:
        print(f'DITARIK: {len(tarik)} rekaman ditandai ditarik: ' + '; '.join(r['id'] for r in tarik[:10]))


def lengkapi(p, a):
    r = p.korpus()
    n, d = impor.lengkapi_openalex(r)
    cadangkan(p.p('korpus.csv'))
    tulis_csv(p.p('korpus.csv'), KOLOM, r)
    ref = sum(1 for x in r if x['ref_openalex'])
    f = Counter(k for x in r for k in x['ref_openalex'].split(PISAH_REF) if k)
    label = baca_json(p.p('label_referensi.json'))
    label.update(impor.label_openalex([k for k, v in f.most_common(2000) if v > 1 and k not in label]))
    tulis_teks(p.p('label_referensi.json'), json.dumps(label, ensure_ascii=False))
    p.simpan('lengkapi', f'{n} dari {d} DOI ditemukan')
    print(f'{n} dari {d} DOI ditemukan di OpenAlex. Referensi versi OpenAlex: {ref} dari {len(r)} dokumen.')
    t = [x['id'] for x in r if x['ditarik']]
    if t:
        print(f'DITARIK: {len(t)}: ' + '; '.join(t))


def gold(p, a):
    r = p.korpus()
    doi = {x['doi'] for x in r if x['doi']}
    jdl = {kunci(x['judul']) for x in r}
    ada, luput = 0, []
    baris = [b.strip() for b in impor.baca_teks(a.berkas).splitlines() if b.strip()]
    for b in baris:
        d = impor.rapikan_doi(b)
        k = kunci(b)
        if d and d in doi or not d and (k in jdl or len(k) > 30 and any(k in j or len(j) > 30 and j in k for j in jdl)):
            ada += 1
        else:
            luput.append(b)
    if not baris:
        raise Galat('Berkas gold kosong. Isi satu DOI atau judul per baris.')
    p.data['gold'] = [ada, len(baris)]
    p.data['gold_rinci'] = [[b, b not in luput] for b in baris]
    p.simpan('gold', f'{ada}/{len(baris)}')
    print(f'Recall terhadap artikel gold: {ada}/{len(baris)} = {100 * ada / len(baris):.0f}%')
    for b in luput:
        print('  LUPUT:', b)


# ---------- penyaringan ----------
def norm_putusan(s, sah='IER'):
    s = (s or '').strip().upper()
    s = {'INCLUDE': 'I', 'EXCLUDE': 'E', 'MASUK': 'I', 'KELUAR': 'E', 'RAGU': 'R', 'MAYBE': 'R'}.get(s, s)
    if s and s not in (sah if isinstance(sah, tuple) else tuple(sah)):
        raise Galat(f'Isian keputusan "{s}" tidak dikenal. Yang sah: {", ".join(sah)}.')
    return s


def putusan(b):
    """Keputusan orang; pada mode ai, baris yang belum disentuh orang memakai usulan AI dan hasilnya dicap."""
    v = putusan_orang(b)
    if not v and pakai_ai(b):
        return 'E' if norm_putusan(b['usulan_ai']) == 'E' else 'I'      # R ikut masuk, supaya tidak hilang diam-diam
    return v


def pakai_ai(b):
    return bool(b.get('ai') and b.get('usulan_ai') and not putusan_orang(b)
                and not any(b.get(k) for k in ('penyaring_1', 'penyaring_2', 'keputusan_akhir')))


def putusan_teks(b):
    """(putusan, alasan) tahap teks penuh. Pada mode ai, sel yang kosong memakai penilaian AI."""
    v = norm_putusan(b.get('teks_penuh'), ('I', 'E', 'TD'))
    if not v and b.get('ai'):
        return norm_putusan(b.get('teks_ai'), ('I', 'E', 'TD')), b.get('alasan_teks_ai') or ''
    return v, b.get('alasan_teks_penuh') or ''


def cap_ai(p):
    """Kalimat peringatan bila ada keputusan penyaringan yang dibuat AI dan belum diperiksa orang."""
    b = p.saringan(False)
    n = sum(1 for x in b if pakai_ai(x))
    return f'PENDAHULUAN: {n} dari {len(b)} rekaman diputuskan AI, belum diperiksa orang' if n else ''


def putusan_orang(b):
    a, x, y = (norm_putusan(b.get(k)) for k in ('keputusan_akhir', 'penyaring_1', 'penyaring_2'))
    if a in ('I', 'E'):
        return a
    if x and y:
        return x if x == y and x != 'R' else ''
    return x if b.get('tunggal') and x != 'R' else ''


def tulis_saringan(p, baris):
    cadangkan(p.p('saringan.xlsx'))
    petunjuk = [['usulan_ai', 'Usulan Claude: I, E, atau R. Tidak dihitung sebagai keputusan.'],
                ['dasar_ai', 'Kutipan persis dari judul atau abstrak yang mendasari usulan.'],
                ['kode_ai', 'Kode kriteria keluar menurut usulan Claude.'],
                ['penyaring_1, penyaring_2', 'Keputusan dua orang, diisi terpisah: I (masuk), E (keluar), R (ragu).'],
                ['keputusan_akhir', 'Wajib diisi bila kedua penyaring berbeda atau ragu.'],
                ['alasan', 'Alasan keluar pada tahap judul dan abstrak. Pakai kode yang sama, misalnya E1.'],
                ['teks_ai, alasan_teks_ai, dasar_teks_ai', 'Penilaian Claude atas teks penuh beserta kutipannya. Hanya dipakai pada mode ai.'],
                ['teks_penuh', 'I (masuk), E (keluar), atau TD (teks tidak diperoleh).'],
                ['alasan_teks_penuh', 'Wajib untuk setiap E pada tahap teks penuh.']]
    xlsx_mini.tulis(p.p('saringan.xlsx'), [
        ('Saringan', SARING, [[b.get(k, '') for k in SARING] for b in baris],
         {'id': 10, 'judul': 48, 'abstrak': 80, 'tahun': 7, 'sumber': 26, 'doi': 20, 'kata_kunci': 28, 'dasar_ai': 36,
          'alasan': 16, 'catatan': 24},
         {'penyaring_1': 'IER', 'penyaring_2': 'IER', 'keputusan_akhir': 'IE', 'teks_penuh': ('I', 'E', 'TD')}),
        ('Petunjuk', ['kolom', 'arti'], petunjuk, {'kolom': 26, 'arti': 90}, {})])


def saring(p, a):
    lama = {b['id']: b for b in p.saringan(False)}
    baris = []
    for r in p.korpus():
        b = {k: r.get(k, '') for k in SARING[:7]}
        b['kata_kunci'] = r['kata_kunci'] or r['kata_indeks']
        b.update({k: lama.get(r['id'], {}).get(k, '') for k in ISIAN})
        baris.append(b)
    ada = {b['id'] for b in baris}
    buang = set(p.data.get('duplikat_manual', []))
    yatim = [b for i, b in lama.items() if i not in ada | buang and any(b.get(k) for k in ISIAN)]
    if yatim:
        raise Galat(f'{len(yatim)} baris yang sudah diisi tidak ada lagi di korpus: '
                    + ', '.join(b['id'] for b in yatim[:8]) + '. Gabungkan ulang dengan semua berkas mentah.')
    tulis_saringan(p, baris)
    p.simpan('saring', f'{len(baris)} baris, {len(ada - set(lama))} baru')
    print(f'{p.p("saringan.xlsx")}: {len(baris)} rekaman ({len(ada - set(lama))} baru, isian lama dipertahankan)')
    print(f'Tanpa abstrak: {sum(1 for b in baris if not b["abstrak"])}')


def usulan(p, a):
    """Memasukkan usulan Claude (CSV: id,usulan,dasar). Dasar harus kutipan persis dari judul atau abstrak."""
    baris = p.saringan()
    peta, tolak, n = {b['id']: b for b in baris}, [], 0
    for u in baca_csv(a.berkas):
        b, v = peta.get(u.get('id', '')), norm_putusan(u.get('usulan'))
        d = (u.get('dasar') or '').strip()
        if not b:
            tolak.append((u.get('id'), 'id tidak ada'))
        elif not v:
            tolak.append((u['id'], 'usulan kosong'))
        elif v != 'R' and (len(kunci(d)) < 8 or kunci(d) not in kunci(b['judul'] + ' ' + b['abstrak'])):
            tolak.append((u['id'], 'dasar bukan kutipan dari judul atau abstrak'))
        else:
            b['usulan_ai'], b['dasar_ai'], b['kode_ai'], n = v, d, (u.get('kode') or '') if v == 'E' else '', n + 1
    tulis_saringan(p, baris)
    p.simpan('usulan', f'{n} diterima, {len(tolak)} ditolak')
    print(f'{n} usulan dimasukkan, {len(tolak)} ditolak, '
          f'{sum(1 for b in baris if not b["usulan_ai"])} rekaman belum punya usulan')
    for i, s in tolak[:30]:
        print(f'  DITOLAK {i}: {s}')


def ringkas(p):
    b = p.saringan()
    h = {'n': len(b), 'I': 0, 'E': 0, 'belum': [], 'konflik': []}
    dua, ai = [], []
    for x in b:
        v, o = putusan(x), putusan_orang(x)
        s1, s2, u = (norm_putusan(x.get(k)) for k in ('penyaring_1', 'penyaring_2', 'usulan_ai'))
        if s1 and s2:
            dua.append((s1, s2))
        if v:
            h[v] += 1
            if u and o:
                ai.append((u, o))
        else:
            h['konflik' if s1 and s2 else 'belum'].append(x['id'])
    h['dua'], h['ai'] = dua, ai
    h['kappa'] = jaringan.kappa(*map(list, zip(*dua))) if dua else None
    h['baris'] = b
    return h


def cek_saring(p, a):
    h = ringkas(p)
    if cap_ai(p):
        print(cap_ai(p))
    print(f'Judul dan abstrak: {h["n"]} rekaman; masuk {h["I"]}, keluar {h["E"]}, belum diputuskan {len(h["belum"])}, '
          f'berbeda atau ragu {len(h["konflik"])}')
    if h['konflik']:
        print('  Perlu keputusan_akhir:', ', '.join(h['konflik'][:20]))
    if h['dua']:
        s = sum(x == y for x, y in h['dua'])
        k = f'{h["kappa"]:.2f}' if h['kappa'] is not None else 'tidak bisa dihitung (semua keputusan sama)'
        print(f'Dua penyaring: {len(h["dua"])} rekaman, sepakat {s}, kappa Cohen {k}')
    elif any(putusan_orang(b) for b in h['baris']):
        print('Hanya satu penyaring. Tulis ini sebagai keterbatasan di naskah.')
    if h['ai']:
        luput = sum(1 for u, v in h['ai'] if v == 'I' and u == 'E')
        print(f'Usulan AI dibanding keputusan orang: {len(h["ai"])} rekaman, sama '
              f'{sum(u == v for u, v in h["ai"])}; artikel masuk yang diusulkan keluar oleh AI: {luput} dari '
              f'{sum(v == "I" for _, v in h["ai"])}')
    p.simpan('cek-saring', f'I {h["I"]}, E {h["E"]}, belum {len(h["belum"]) + len(h["konflik"])}')


# ---------- peta bibliometrik ----------
def baca_tesaurus(path):
    """Format tesaurus VOSviewer: label<TAB>replace by. Pengganti kosong berarti dibuang."""
    h = {}
    if path:
        for b in impor.baca_teks(path).splitlines()[1:]:
            x = [y.strip().lower() for y in b.split('\t')]
            if x[0]:
                h[x[0]] = x[1] if len(x) > 1 else ''
    return h


def kata_dokumen(rek, medan, tes):
    """Kata kunci tiap dokumen setelah tesaurus, dan daftar varian yang disatukan otomatis."""
    mentah = [[k.lower().replace('–', '-') for k in bagi(r[medan])] for r in rek]
    frek = Counter(k for d in mentah for k in set(d))
    bentuk = defaultdict(list)
    for k in frek:                              # hanya beda tanda hubung, spasi, atau singkatan dalam kurung, atau jamak -s
        s = re.sub(r'[\s\-/_]+', '', re.sub(r'(?<=\w)\s*\([^)]*\)$', '', k))
        bentuk[s[:-1] if len(s) > 5 and s.endswith('s') and not s.endswith(('ss', 'is', 'us')) else s].append(k)
    satu = {}
    for v in bentuk.values():
        if len(v) > 1:
            u = max(v, key=lambda k: (frek[k], '- ' not in k, '-' in k, -len(k), k))
            satu.update({k: u for k in v if k != u})

    def ganti(k):
        k = tes.get(k, k)
        k = satu.get(k, k)
        return tes.get(k, k)
    return [sorted({ganti(k) for k in d} - {''}) for d in mentah], satu


def pilih_rujukan(rek):
    n = len(rek)
    a, b = (sum(1 for r in rek if r[k]) for k in ('referensi', 'ref_openalex'))
    asal = {x for r in rek if r['referensi'] for x in r['asal'].split('; ') if x in ('Scopus', 'Web of Science')}
    campur = len(asal) > 1
    if b and (b >= a or campur and b >= .7 * n):
        return 'ref_openalex', b, ''
    pesan = ('Referensi berasal dari Scopus dan Web of Science yang penulisannya berbeda, jadi kopling antarbasis '
             'data kurang tercatat. Jalankan perintah lengkapi untuk menyeragamkannya.') if campur else ''
    return 'referensi', a, pesan


def pilih_dokumen(p, semua):
    rek = p.korpus()
    if semua or not os.path.exists(p.p('saringan.xlsx')):
        return rek, 'seluruh korpus' + ('' if semua else ' (belum ada penyaringan)')
    masuk = {b['id'] for b in p.saringan() if putusan(b) == 'I'}
    if not masuk:
        return rek, 'seluruh korpus (belum ada keputusan masuk)'
    ket = 'dokumen yang lolos penyaringan judul dan abstrak'
    return [r for r in rek if r['id'] in masuk], ket + (' (sebagian atau semua diputuskan AI)' if cap_ai(p) else '')


def ciri_klaster(kata, lab):
    """Kata kunci yang khas untuk tiap klaster dibanding klaster lain."""
    n, f = len(kata), Counter(k for d in kata for k in d)
    h = {}
    for c in set(lab):
        g = [d for d, l in zip(kata, lab) if l == c]
        fc = Counter(k for d in g for k in d)
        nilai = {k: v / len(g) * math.log((v / len(g) + .01) / ((f[k] - v) / max(1, n - len(g)) + .01))
                 for k, v in fc.items() if v > 1 or len(g) < 8}
        h[c] = [k for k, v in sorted(nilai.items(), key=lambda x: (-x[1], x[0])) if v > 0][:6]
    return h


def peta(p, a):
    rek, ket = pilih_dokumen(p, a.semua)
    if len(rek) < 5:
        raise Galat(f'Hanya {len(rek)} dokumen. Peta bibliometrik tidak bermakna.')
    n, bhs = len(rek), a.bahasa_gambar
    out = lambda *x: p.p('peta', *x)
    os.makedirs(out(), exist_ok=True)
    for f in os.listdir(out()):
        if f.endswith('.svg'):
            os.remove(out(f))
    G = gambar.T[bhs]
    ingat = [] if n >= 50 else [f'Korpus hanya {n} dokumen; baca klaster dan tema sebagai penjajakan.']

    # deskriptif
    th = Counter(int(r['tahun']) for r in rek if r['tahun'])
    if not th:
        raise Galat('Tidak ada tahun terbit di korpus.')
    tahun = list(range(min(th), max(th) + 1))
    tulis_csv(out('tahun.csv'), ['tahun', 'dokumen'], [[t, th[t]] for t in tahun])
    tulis_teks(out('gambar-1-tahun.svg'), gambar.kolom_tahun([(t, th[t]) for t in tahun], bhs))
    if max(th) >= datetime.date.today().year:
        ingat.append(f'Tahun {max(th)} belum lengkap; penurunannya jangan dibaca sebagai tren.')
    sb = defaultdict(Counter)
    for r in rek:
        if r['sumber']:
            sb[kunci(r['sumber'])][r['sumber']] += 1
    sb = sorted(((c.most_common(1)[0][0], sum(c.values())) for c in sb.values()), key=lambda x: (-x[1], x[0]))
    kum, total, zona = 0, sum(v for _, v in sb), []
    for s, v in sb:                             # zona Bradford: tiga bagian dokumen yang kira-kira sama
        kum += v
        zona.append([s, v, kum, min(3, 1 + int(3 * (kum - v) / total))])
    tulis_csv(out('sumber.csv'), ['sumber', 'dokumen', 'kumulatif', 'zona_bradford'], zona)
    if sb and sb[0][1] > 1:
        tulis_teks(out('gambar-2-sumber.svg'), gambar.batang(sb[:10], G['sumber']))
    pn = Counter(x for r in rek for x in dict.fromkeys(bagi(r['penulis'])))
    tulis_csv(out('penulis.csv'), ['penulis', 'dokumen'], sorted(pn.items(), key=lambda x: (-x[1], x[0])))
    ng = Counter(x for r in rek for x in bagi(r['negara']))
    bn = sum(1 for r in rek if r['negara'])
    lintas = sum(1 for r in rek if len(bagi(r['negara'])) > 1)
    tulis_csv(out('negara.csv'), ['negara', 'dokumen'], sorted(ng.items(), key=lambda x: (-x[1], x[0])))
    ins = Counter(x for r in rek for x in impor.institusi(r['afiliasi']))
    tulis_csv(out('institusi.csv'), ['institusi', 'dokumen'], sorted(ins.items(), key=lambda x: (-x[1], x[0])))
    if ng:
        tulis_teks(out('gambar-3-negara.svg'),
                   gambar.batang(sorted(ng.items(), key=lambda x: (-x[1], x[0]))[:10], G['negara']))

    # sitasi: NC = sitasi dibagi rata-rata sitasi dokumen seangkatan dalam korpus
    kt = [int(r['kutipan']) if r['kutipan'] else None for r in rek]
    rata = {t: [k for k, r in zip(kt, rek) if k is not None and r['tahun'] == str(t)] for t in tahun}
    rata = {t: sum(v) / len(v) if v else 0 for t, v in rata.items()}
    nc = [k / rata[int(r['tahun'])] if k and r['tahun'] and rata[int(r['tahun'])] else 0.0 for k, r in zip(kt, rek)]
    if None in kt:
        ingat.append(f'{kt.count(None)} dokumen tidak punya jumlah sitasi dan dihitung 0 dalam peringkat.')
    if len({r['asal'] for r in rek}) > 1:
        ingat.append('Jumlah sitasi berasal dari basis data yang berbeda-beda, jadi tidak sepenuhnya sebanding.')

    # kopling bibliografis
    kol, nref, pesan = pilih_rujukan(rek)
    if pesan:
        ingat.append(pesan)
    label, ref = {}, []
    for r in rek:
        s = set()
        for x in r[kol].split(PISAH_REF):
            if x:
                k = kunci_referensi(x)
                if k:
                    label.setdefault(k, x)
                    s.add(k)
        ref.append(s)
    sama, bobot = jaringan.kopling(ref)
    minimal = a.min_klaster or max(3, math.ceil(n / 10))
    lab, q, stabil, gab = jaringan.klaster(n, bobot, a.resolusi, min_anggota=minimal)
    if nref < .7 * n:
        ingat.append(f'Hanya {nref} dari {n} dokumen punya daftar referensi; klaster dokumen kurang mewakili korpus. '
                     'Bila ada DOI, jalankan perintah lengkapi.')
    if stabil < .6 and any(lab):
        ingat.append(f'Klaster dokumen kurang stabil (kesamaan antarulangan {stabil:.2f}). Baca sebagai penjajakan.')
    if q < .3 and any(lab):
        ingat.append(f'Batas antarklaster lemah (modularitas {q:.2f}).')
    tl, tls = [0] * n, [0] * n
    for (i, j), v in sama.items():
        for x in (i, j):
            tl[x] += 1
            tls[x] += v

    def skala(v):                               # 1-10, Marzi dkk. (2025) persamaan 1
        lo, hi = min(v), max(v)
        return [1 + 9 * (x - lo) / (hi - lo) if hi > lo else 1.0 for x in v]
    cbis = [x * y * z for x, y, z in zip(skala(nc), skala(tl), skala(tls))]

    # sitasi antardokumen korpus
    if kol == 'ref_openalex':
        milik = [r['id_openalex'] for r in rek]
    else:
        milik = [kunci(r['judul'])[:45] for r in rek]
    lcs = [sum(1 for s in ref if m in s) if m else 0 for m in milik]
    rj = Counter(k for s in ref for k in s)
    jdl = baca_json(p.p('label_referensi.json')) if kol == 'ref_openalex' else {
        k: impor.label_referensi(x) for k, x in label.items()}
    tulis_csv(out('referensi.csv'), ['kunci', 'referensi', 'dikutip_oleh'],
              [[k, jdl.get(k, k), v] for k, v in rj.most_common(50)])
    tulis_csv(out('sitasi_internal.csv'), ['dari', 'ke'],
              [[r['id'], x['id']] for r, s in zip(rek, ref) for x, m in zip(rek, milik) if m and m in s and x is not r])

    # kata kunci
    medan = 'kata_kunci' if sum(1 for r in rek if r['kata_kunci']) >= .5 * n else 'kata_indeks'
    if medan == 'kata_indeks':
        ingat.append('Kata kunci penulis kurang dari separuh korpus, jadi dipakai kata kunci buatan basis data.')
    kata, satu = kata_dokumen(rek, medan, baca_tesaurus(a.tesaurus))
    tulis_teks(out('kata_dokumen.json'), json.dumps({r['id']: d for r, d in zip(rek, kata)}, ensure_ascii=False))
    sambung.tulis_bibliometrix(out('korpus_bibliometrix.csv'), rek, [[jdl.get(k, k) for k in sorted(s)] for s in ref], kata)
    tulis_teks(out('analisis.R'), sambung.r_skrip(bhs))
    asli = {x.replace(';', ',').upper(): x for x in [r[k] for r in rek for k in ('sumber', 'judul')] + list(jdl.values())
            + [i for r in rek for i in impor.institusi(r['afiliasi'])] if x}
    tulis_csv(out('nama_asli.csv'), ['kunci', 'asli'], asli.items())
    fk = Counter(k for d in kata for k in d)
    mink = a.min_kata or next(m for m in range(2, 10 ** 6) if sum(1 for v in fk.values() if v >= m) <= 60)
    pil = sorted((k for k, v in fk.items() if v >= mink), key=lambda k: (-fk[k], k))
    tulis_csv(out('varian_kata.csv'), ['varian', 'disatukan_ke'], sorted(satu.items()))
    tema, kel, kb, lk = [], [], Counter(), []
    if len(pil) >= 6:
        kb, eq = jaringan.kemunculan_bersama(kata, pil)
        lk, _, _, _ = jaringan.klaster(len(pil), eq, a.resolusi, min_anggota=3)
        for c in range(1, max(lk) + 1):
            g = [i for i in range(len(pil)) if lk[i] == c]
            dlm = sum(v for (i, j), v in eq.items() if lk[i] == c and lk[j] == c)
            luar = sum(v for (i, j), v in eq.items() if (lk[i] == c) != (lk[j] == c))
            tema.append((pil[g[0]], 10 * luar, 100 * dlm / len(g), sum(fk[pil[i]] for i in g)))
            kel.append((', '.join(pil[i] for i in g[:2]), [(pil[i], fk[pil[i]]) for i in g]))
        if kel:
            sisi = {(pil[i], pil[j]): v for (i, j), v in kb.items() if lk[i] == lk[j]}
            tulis_teks(out('gambar-4-kata-kunci.svg'), gambar.kelompok_kata(kel, sisi, bhs))
        if len(tema) >= 3:
            tulis_teks(out('gambar-5-tematik.svg'), gambar.tematik(tema, bhs))
        tulis_csv(out('tema.csv'), ['tema', 'sentralitas', 'kepadatan', 'kemunculan'],
                  [[x[0], f'{x[1]:.2f}', f'{x[2]:.2f}', x[3]] for x in tema])
    else:
        ingat.append('Kata kunci yang berulang terlalu sedikit untuk peta tematik.')
    tulis_csv(out('kata_kunci.csv'), ['kata_kunci', 'dokumen', 'kelompok'],
              [[k, v, lk[pil.index(k)] if lk and k in pil else ''] for k, v in
               sorted(fk.items(), key=lambda x: (-x[1], x[0]))])

    # nama klaster dari jalan sebelumnya dipertahankan bila isinya masih sama
    anggota = {c: {r['id'] for r, l in zip(rek, lab) if l == c} for c in range(1, max(lab) + 1)}
    nm = {}
    if os.path.exists(out('klaster.csv')) and os.path.exists(out('dokumen.csv')):
        lama = defaultdict(set)
        for b in baca_csv(out('dokumen.csv')):
            lama[b['klaster']].add(b['id'])
        for b in baca_csv(out('klaster.csv')):
            for c, s in anggota.items():
                o = lama.get(b['klaster'], set())
                if b['nama'] and o and len(s & o) / len(s | o) >= .6:
                    nm[c] = b['nama']
    ciri = ciri_klaster(kata, lab)
    urut = sorted(range(n), key=lambda i: (lab[i] or 999, -cbis[i], -nc[i], rek[i]['id']))
    tulis_csv(out('dokumen.csv'), ['id', 'klaster', 'judul', 'penulis', 'tahun', 'sumber', 'doi', 'sitasi',
                                   'sitasi_ternormalisasi', 'dikutip_dalam_korpus', 'tautan', 'kekuatan_tautan', 'cbis'],
              [[rek[i]['id'], lab[i], rek[i]['judul'], rek[i]['penulis'], rek[i]['tahun'], rek[i]['sumber'],
                rek[i]['doi'], rek[i]['kutipan'], f'{nc[i]:.3f}', lcs[i], tl[i], tls[i], f'{cbis[i]:.2f}']
               for i in urut])
    tulis_csv(out('klaster.csv'), ['klaster', 'nama', 'dokumen', 'tahun_median', 'kata_khas', 'dokumen_inti'],
              [[c, nm.get(c, ''), len(s), sorted(int(r['tahun'] or 0) for r in rek if r['id'] in s)[len(s) // 2],
                '; '.join(ciri.get(c, [])), '; '.join(rek[i]['id'] for i in [j for j in urut if lab[j] == c][:5])]
               for c, s in anggota.items()])
    os.makedirs(out('grafik'), exist_ok=True)
    for f in os.listdir(out('grafik')):
        os.remove(out('grafik', f))
    rujukan = [[jdl.get(x, x) for x in s] for s in ref]
    for k, v in grafik.semua(rek, kata, rujukan,
                             [(r['id'], x['id']) for r, s in zip(rek, ref) for x, m in zip(rek, milik) if m and m in s and x is not r],
                             [impor.institusi(r['afiliasi']) for r in rek], bhs, datetime.date.today().year).items():
        tulis_teks(out('grafik', k + '.svg'), v)
    if any(lab):
        tulis_teks(out('gambar-6-klaster-tahun.svg'), waktu_svg(rek, lab, nm, ciri, tahun, bhs))
    vos(out, rek, lab, sama, nc, pil, lk, kb, fk)
    vos_online(p)
    vos_bersama(p, rujukan, [bagi(r['negara']) for r in rek])

    p.data['peta'] = {
        'n': n, 'cakupan': ket, 'tahun': [min(th), max(th)], 'referensi': kol, 'n_referensi': nref,
        'referensi_unik': len(rj), 'sumber': len(sb), 'penulis': len(pn), 'negara': len(ng), 'lintas_negara': lintas,
        'n_negara': bn, 'resolusi': a.resolusi, 'min_klaster': minimal, 'digabung': gab, 'tanpa': lab.count(0),
        'klaster': max(lab), 'modularitas': round(q, 3), 'stabil': round(stabil, 3), 'medan_kata': medan,
        'min_kata': mink, 'kata_dipakai': len(pil), 'ingat': ingat, 'bahasa': bhs,
        'tesaurus': os.path.basename(a.tesaurus or ''), 'ids': sorted(r['id'] for r in rek)}
    p.data.pop('pilih', None)
    if os.path.isdir(out('hasil')):              # gambar R dari peta lama tidak boleh ikut masuk naskah
        shutil.rmtree(out('hasil'))
        print('Grafik R dari peta sebelumnya dihapus. Jalankan grafik lagi.')
    p.data.pop('grafik_r', None)
    potret_vos(p)
    p.simpan('peta', f'{n} dokumen, {max(lab)} klaster, resolusi {a.resolusi}')
    print(f'{n} dokumen ({ket}); {len(sb)} sumber, {len(pn)} penulis, {len(rj)} referensi unik')
    print(f'Klaster dokumen: {max(lab)}, modularitas {q:.2f}, kestabilan {stabil:.2f}, tanpa klaster {lab.count(0)}')
    for c, s in anggota.items():
        print(f'  {c}. {len(s)} dokumen; {nm.get(c) or "BELUM DINAMAI"}; {", ".join(ciri.get(c, []))}')
    for x in ingat:
        print('PERHATIAN:', x)


def waktu_svg(rek, lab, nm, ciri, tahun, bhs):
    G = gambar.T[bhs]
    brs = []
    for c in list(range(1, max(lab) + 1)) + ([0] if 0 in lab else []):
        t = f'{c}. {nm.get(c) or ", ".join(ciri.get(c, [])[:2]) or G["klaster"]}' if c else G['tanpa']
        brs.append((t, Counter(int(r['tahun']) for r, l in zip(rek, lab) if l == c and r['tahun'])))
    return gambar.petak_waktu(brs, tahun, bhs)


def vos(out, rek, lab, sama, nc, pil, lk, kb, fk):
    """Berkas map dan network untuk VOSviewer (Create > based on network data)."""
    t = lambda s: re.sub(r'[\t\r\n"]', ' ', str(s))
    m = ['id\tlabel\tcluster\tweight<Norm. citations>\tscore<Pub. year>']
    for i, r in enumerate(rek):
        m.append(f'{i + 1}\t{t((bagi(r["penulis"]) or ["?"])[0])} ({r["tahun"]})\t{lab[i] or max(lab) + 1}\t{nc[i]:.3f}\t'
                 f'{r["tahun"] or 0}')
    tulis_teks(out('vos-dokumen-map.txt'), '\n'.join(m))
    tulis_teks(out('vos-dokumen-network.txt'), '\n'.join(f'{i + 1}\t{j + 1}\t{v}' for (i, j), v in sama.items()))
    if lk:
        tulis_teks(out('vos-kata-map.txt'), 'id\tlabel\tcluster\tweight<Occurrences>\n' + '\n'.join(
            f'{i + 1}\t{t(k)}\t{lk[i] or max(lk) + 1}\t{fk[k]}' for i, k in enumerate(pil)))
        tulis_teks(out('vos-kata-network.txt'), '\n'.join(f'{i + 1}\t{j + 1}\t{v}' for (i, j), v in kb.items()))


def vos_online(p):
    """Dua peta interaktif yang bisa dibuka di peramban tanpa memasang apa pun."""
    def baca(nm):
        f = p.p('peta', nm)
        return [b.split('\t') for b in open(f, encoding='utf-8').read().split('\n') if b] if os.path.exists(f) else []
    kl = {int(x['klaster']): x['nama'] or ', '.join(bagi(x['kata_khas'])[:2]) or f'Klaster {x["klaster"]}'
          for x in baca_csv(p.p('peta', 'klaster.csv'))}
    dok = {x['id']: x for x in baca_csv(p.p('peta', 'dokumen.csv'))}
    ada = set(dok)
    rek = [r for r in p.korpus() if r['id'] in ada]
    m, s = baca('vos-dokumen-map.txt')[1:], baca('vos-dokumen-network.txt')
    if m and s:
        kl.setdefault(max(kl or [0]) + 1, 'Tanpa klaster')
        simpul = [{'id': int(b[0]), 'label': b[1], 'cluster': int(b[2]), 'judul': r['judul'], 'sumber': r['sumber'],
                   'url': f'https://doi.org/{r["doi"]}' if r['doi'] else r['url'],
                   'weights': {'Norm. citations': float(b[3]), 'Citations': int(r['kutipan'] or 0), 'Documents': 1},
                   'scores': {'Pub. year': int(b[4])}} for b, r in zip(m, rek)]
        tersambung = {int(x) for b in s for x in b[:2]}
        simpul = [x for x in simpul if x['id'] in tersambung]
        d = sambung.vos_json(simpul, {(int(b[0]) - 1, int(b[1]) - 1): int(b[2]) for b in s}, kl,
                             'Bibliographic coupling', f'{len(simpul)} documents',
                             '<div><b>{judul}</b><br>{sumber}</div>')
        tulis_teks(p.p('peta', 'vosviewer-dokumen.json'), json.dumps(d, ensure_ascii=False))
        tulis_teks(p.p('peta', 'vosviewer-dokumen.html'), sambung.vos_html(d, 'Bibliographic coupling'))
    m, s = baca('vos-kata-map.txt')[1:], baca('vos-kata-network.txt')
    if m and s:
        nama_k = {}
        for b in m:                             # peta sudah terurut menurut kemunculan
            nama_k.setdefault(int(b[2]), []).append(b[1])
        d = sambung.vos_json([{'id': int(b[0]), 'label': b[1], 'cluster': int(b[2]),
                               'weights': {'Occurrences': int(b[3])}} for b in m],
                             {(int(b[0]) - 1, int(b[1]) - 1): int(b[2]) for b in s},
                             {c: ', '.join(v[:2]) for c, v in nama_k.items()}, 'Keyword co-occurrence',
                             f'{len(m)} keywords')
        tulis_teks(p.p('peta', 'vosviewer-kata.json'), json.dumps(d, ensure_ascii=False))
        tulis_teks(p.p('peta', 'vosviewer-kata.html'), sambung.vos_html(d, 'Keyword co-occurrence'))


def vos_bersama(p, rujukan, negara):
    """Peta VOSviewer untuk ko-sitasi rujukan dan kerja sama negara."""
    for nm, l, kw, label, bobot, jd in (
            ('ko-sitasi', rujukan, {'minimal': 3, 'hubung': 2}, grafik.ringkas, 'Citations', 'Reference co-citation'),
            ('negara', negara, {'minimal': 1}, str, 'Documents', 'Country collaboration')):
        for e in ('json', 'html', 'png'):
            if os.path.exists(p.p('peta', f'vosviewer-{nm}.{e}')):
                os.remove(p.p('peta', f'vosviewer-{nm}.{e}'))
        j = grafik.simpul_sisi(l, **kw)
        if not j:
            continue
        nama, f, w, kl = j
        kelompok = defaultdict(list)
        for x, c in zip(nama, kl):              # nama sudah terurut menurut frekuensi
            kelompok[c or max(kl) + 1].append(label(x))
        d = sambung.vos_json([{'id': i + 1, 'label': label(x), 'cluster': c or max(kl) + 1, 'nama': x, 'weights': {bobot: f[x]}}
                              for i, (x, c) in enumerate(zip(nama, kl))], w,
                             {c: ', '.join(v[:2]) for c, v in sorted(kelompok.items())}, jd, f'{len(nama)} items', '<div>{nama}</div>')
        tulis_teks(p.p('peta', f'vosviewer-{nm}.json'), json.dumps(d, ensure_ascii=False))
        tulis_teks(p.p('peta', f'vosviewer-{nm}.html'), sambung.vos_html(d, jd))


def potret_vos(p):
    """Gambar peta VOSviewer untuk naskah. Tanpa peramban, pengguna menyimpannya sendiri lewat tombol kamera."""
    ada = [x for x in ('dokumen', 'kata', 'ko-sitasi', 'negara') if os.path.exists(p.p('peta', f'vosviewer-{x}.json'))]
    for x in ada:                               # gambar dari peta lama tidak boleh ikut masuk naskah
        if os.path.exists(p.p('peta', f'vosviewer-{x}.png')):
            os.remove(p.p('peta', f'vosviewer-{x}.png'))
    b, gagal = sambung.cari_peramban(), []
    for x in ada:
        if not b or not sambung.vos_gambar(baca_json(p.p('peta', f'vosviewer-{x}.json')), p.p('peta', f'vosviewer-{x}.png'),
                                           ('Cluster' if x == 'dokumen' else 'Group') if p.data.get('peta', {}).get('bahasa') == 'en'
                                           else ('Klaster' if x == 'dokumen' else 'Kelompok'), b):
            gagal.append(x)
    if gagal:
        print('PERHATIAN: gambar VOSviewer belum dibuat karena ' + ('Chrome atau Edge tidak ditemukan' if not b else 'peramban gagal memotret')
              + '. Buka ' + ', '.join(f'vosviewer-{x}.html' for x in gagal) + ', klik ikon kamera, lalu simpan gambarnya sebagai '
              + ', '.join(f'peta/vosviewer-{x}.png' for x in gagal) + '.')
    elif ada:
        print('Gambar VOSviewer untuk naskah: ' + ', '.join(f'peta/vosviewer-{x}.png' for x in ada))


def beri_nama(p, a):
    f = p.p('peta', 'klaster.csv')
    if not os.path.exists(f):
        raise Galat('Peta belum ada. Jalankan perintah peta lebih dulu.')
    b, pas = baca_csv(f), dict(x.split('=', 1) for x in a.nama)
    asing = set(pas) - {x['klaster'] for x in b}
    if asing:
        raise Galat('Klaster tidak ada: ' + ', '.join(asing))
    for x in b:
        x['nama'] = pas.get(x['klaster'], x['nama'])
    tulis_csv(f, list(b[0]), b)
    d = {x['id']: int(x['klaster']) for x in baca_csv(p.p('peta', 'dokumen.csv'))}
    rek = [r for r in p.korpus() if r['id'] in d]
    lo, hi = p.data['peta']['tahun']
    tulis_teks(p.p('peta', 'gambar-6-klaster-tahun.svg'), waktu_svg(
        rek, [d[r['id']] for r in rek], {int(x['klaster']): x['nama'] for x in b},
        {int(x['klaster']): bagi(x['kata_khas']) for x in b}, list(range(lo, hi + 1)), p.data['peta']['bahasa']))
    vos_online(p)
    potret_vos(p)
    p.simpan('nama', '; '.join(a.nama))
    print('Nama klaster disimpan:', '; '.join(f'{x["klaster"]}. {x["nama"] or "BELUM DINAMAI"}' for x in b))


# ---------- memilih, ekstraksi, PRISMA ----------
def pilih(p, a):
    f = p.p('peta', 'dokumen.csv')
    if not os.path.exists(f):
        raise Galat('Peta belum ada. Jalankan perintah peta lebih dulu.')
    d = baca_csv(f)
    if a.jumlah and a.jumlah < len(d):
        g = defaultdict(list)
        for x in d:                             # sudah terurut CBIS di dalam klaster
            g[x['klaster']].append(x)
        if a.urut == 'nc':
            for v in g.values():
                v.sort(key=lambda x: -float(x['sitasi_ternormalisasi']))
        jatah = {c: a.jumlah * len(v) / len(d) for c, v in g.items()}
        ambil = {c: max(math.ceil(len(g[c]) / 10), int(j)) for c, j in jatah.items()}
        for c in sorted(jatah, key=lambda c: int(jatah[c]) - jatah[c]):
            if sum(ambil.values()) < a.jumlah:
                ambil[c] += 1
        ids = [x['id'] for c, v in g.items() for x in v[:ambil[c]]]
        cara = f'{a.urut.upper()} per klaster, jatah sebanding ukuran klaster'
    else:
        ids, cara = [x['id'] for x in d], 'semua dokumen yang dipetakan'
    tambah = [x for x in (a.tambah or '').split(',') if x and x not in ids]
    asing = set(tambah) - {x['id'] for x in d}
    if asing:
        raise Galat('Id tidak ada di peta: ' + ', '.join(asing))
    p.data['pilih'] = {'ids': ids + tambah, 'cara': cara, 'tambah': tambah}
    p.simpan('pilih', f'{len(ids) + len(tambah)} dari {len(d)}; {cara}; tambahan {len(tambah)}')
    print(f'{len(ids) + len(tambah)} dari {len(d)} dokumen untuk telaah teks penuh ({cara}; tambahan manual {len(tambah)})')
    nol = sum(1 for x in d if x['klaster'] == '0' and x['id'] not in ids + tambah)
    if nol:
        print(f'{nol} dokumen tanpa klaster tidak terpilih. Baca judulnya; tambahkan yang penting lewat --tambah.')


def terpilih(p):
    if p.data.get('pilih'):
        return set(p.data['pilih']['ids'])
    return set(p.data.get('peta', {}).get('ids', []))


def matriks(p, a):
    kl = {b['id']: b['klaster'] for b in baca_csv(p.p('peta', 'dokumen.csv'))} \
        if os.path.exists(p.p('peta', 'dokumen.csv')) else {}
    s = {b['id']: b for b in p.saringan()}
    pil = terpilih(p) or {i for i, b in s.items() if putusan(b) == 'I'}
    masuk = {i for i in pil if putusan_teks(s.get(i, {}))[0] == 'I'}
    ket = 'lolos teks penuh'
    if not masuk:
        masuk, ket = pil, 'terpilih, teks penuh belum dinilai'
    f = p.p('ekstraksi.xlsx')
    lama = xlsx_mini.baca(f) if os.path.exists(f) else []
    tambah = [x.strip() for x in (a.kolom or '').split(',') if x.strip()]
    tambah += [x['kode'] for x in p.data.get('rancangan', {}).get('mutu', []) if x['kode'] not in tambah and (tambah or lama)]
    if not tambah and not lama:
        raise Galat('Sebutkan kolom ekstraksi sesuai pertanyaan penelitian, misalnya --kolom "dataset,metode,metrik"')
    kep = list(lama[0]) if lama else MATRIKS + []
    for k in tambah:
        for x in (k, f'{k} (kutipan, hlm.)'):
            if x not in kep:
                kep.append(x)
    isi = {b['id']: b for b in lama}
    baris = []
    for r in p.korpus():
        if r['id'] in masuk:
            b = dict(isi.get(r['id'], {}))
            b.update({k: r.get(k, '') for k in MATRIKS}, klaster=kl.get(r['id'], ''))
            baris.append(b)
    ganjil = [i for i, b in isi.items() if i not in masuk and any(v for k, v in b.items() if k not in MATRIKS)]
    baris += [isi[i] for i in ganjil]
    baris.sort(key=lambda b: (int(b['klaster'] or 99), b['tahun'], b['id']))
    cadangkan(f)
    xlsx_mini.tulis(f, [('Ekstraksi', kep, [[b.get(k, '') for k in kep] for b in baris],
                         {'judul': 44, 'penulis': 26, 'tahun': 7, 'klaster': 8, 'id': 10,
                          **{k: 26 for k in kep[len(MATRIKS):]}}, {})])
    p.simpan('matriks', f'{len(baris)} studi, {len(kep) - len(MATRIKS)} kolom isian')
    print(f'{f}: {len(baris)} studi ({ket}). Isian lama dipertahankan.')
    if ganjil:
        print('PERIKSA: sudah diekstrak tetapi tidak lagi masuk:', ', '.join(ganjil))


def hitung_prisma(p):
    d = p.data
    if 'sumber' not in d:
        raise Galat('Belum ada data. Jalankan perintah gabung lebih dulu.')
    h = ringkas(p)
    sb = Counter()
    for a, j, _ in d['sumber']:
        sb[a] += j
    s = {b['id']: b for b in h['baris']}
    masuk = {i for i, b in s.items() if putusan(b) == 'I'}
    petaid = set(d.get('peta', {}).get('ids', []))
    pil = terpilih(p)
    masalah = []
    if h['n'] != d['korpus']:
        masalah.append(f'saringan.xlsx berisi {h["n"]} rekaman, korpus {d["korpus"]}. Jalankan saring lagi.')
    if h['belum'] or h['konflik']:
        masalah.append(f'{len(h["belum"]) + len(h["konflik"])} rekaman belum punya keputusan judul-abstrak.')
    if cap_ai(p):
        masalah.append(cap_ai(p) + '.')
    if petaid != masuk:
        masalah.append('Peta tidak dibuat dari dokumen yang lolos penyaringan terakhir. Jalankan peta lagi.')
        if not petaid <= masuk:
            pil = masuk
    tp = {i: putusan_teks(s[i])[0] for i in pil if i in s}
    c = Counter(tp.values())
    if c['']:
        masalah.append(f'{c[""]} dokumen belum dinilai teks penuhnya.')
    luar = [i for i, b in s.items() if b.get('teks_penuh') and i not in pil]
    if luar:
        masalah.append(f'{len(luar)} dokumen punya isian teks_penuh padahal tidak terpilih: ' + ', '.join(luar[:8]))
    e2 = [i for i, v in tp.items() if v == 'E']
    if any(not putusan_teks(s[i])[1] for i in e2):
        masalah.append('Ada dokumen yang keluar pada tahap teks penuh tanpa alasan.')
    e1 = [i for i, b in s.items() if putusan(b) == 'E']
    a1 = Counter(s[i].get('alasan') or pakai_ai(s[i]) and s[i].get('kode_ai') or 'Tanpa alasan' for i in e1).most_common()
    kk = {k['kode']: f"{k['kode']}: {k['keluar']}" for k in d.get('rancangan', {}).get('kriteria', [])}
    a1 = [(kk.get(x, x), j) for x, j in a1 if x != 'Tanpa alasan']
    putus = not (h['belum'] or h['konflik'])
    lengkap = putus and not c['']
    bila = lambda v: v if putus else None
    return {'total': sum(sb.values()), 'sumber': sb.most_common(), 'duplikat': d['duplikat'], 'sebelum': d['sebelum'],
            'disaring': h['n'], 'buang_judul': bila(h['E']), 'alasan_judul': a1, 'dipetakan': bila(len(masuk)),
            'tak_sampel': bila(len(masuk - pil)), 'dicari': bila(len(pil)), 'tak_dapat': c['TD'] if lengkap else None,
            'dinilai': len(pil) - c['TD'] if lengkap else None, 'buang_penuh': len(e2) if lengkap else None,
            'alasan_penuh': [(kk.get(x, x), j) for x, j in Counter(putusan_teks(s[i])[1] or 'Tanpa alasan' for i in e2).most_common()], 'masuk': c['I'] if lengkap else None,
            'draf': bool(masalah), 'masalah': masalah,
            'cap': bool(cap_ai(p))}


def prisma(p, a):
    h = hitung_prisma(p)
    bhs = a.bahasa_gambar or p.data.get('peta', {}).get('bahasa', 'id')
    tulis_teks(p.p('prisma.svg'), gambar.prisma(h, bhs))
    p.simpan('prisma', 'draf' if h['draf'] else 'lengkap')
    print(f'{p.p("prisma.svg")}: ' + ('DRAF' if h['draf'] else 'lengkap'))
    for x in h['masalah']:
        print('  BELUM:', x)
    print(json.dumps({k: v for k, v in h.items() if k not in ('masalah', 'draf', 'cap')}, ensure_ascii=False))


# ---------- grafik R, lensa, uji buta, gambar alur ----------
def grafik_r(p, a):
    f = p.p('peta', 'analisis.R')
    if not os.path.exists(f):
        raise Galat('Peta belum ada. Jalankan perintah peta lebih dulu.')
    n = len(os.listdir(p.p('peta', 'grafik')))
    rs = a.rscript or shutil.which('Rscript')
    if not rs:
        print(f'R tidak ada di sini. {n} grafik versi Python tersedia di {p.p("peta", "grafik")} dan dipakai di naskah.')
        print(f'Untuk 30 lebih grafik bibliometrix, jalankan di komputer yang punya R: Rscript {f}')
        return
    print('Menjalankan bibliometrix di R. Pemasangan paket pertama kali bisa beberapa menit.')
    h = subprocess.run([rs, f], capture_output=True, text=True)
    c = p.p('peta', 'hasil', 'catatan.txt')
    if h.returncode or not os.path.exists(c):
        raise Galat('Skrip R berhenti: ' + h.stderr.strip()[-600:])
    b = open(c, encoding='utf-8').read().splitlines()
    p.data['grafik_r'] = {'bibliometrix': b[0].split()[-1], 'r': b[1]}
    j = baca_csv(p.p('peta', 'hasil', 'daftar-gambar.csv'))
    gl = p.p('peta', 'hasil', 'galeri.html')      # gambarnya ditanam, supaya galeri tetap utuh bila dikirim sendirian
    tulis_teks(gl, re.sub(r'src="([\w-]+\.png)"', lambda m: 'src="data:image/png;base64,' + base64.b64encode(
        open(p.p('peta', 'hasil', m[1]), 'rb').read()).decode() + '"', open(gl, encoding='utf-8').read()))
    p.simpan('grafik', f'{len(j)} gambar dari {b[0]}')
    print(f'{len(j)} gambar di {p.p("peta", "hasil")}. Buka galeri.html untuk melihat semuanya.')
    for x in b:
        if ' GAGAL' in x:
            print('  TIDAK DIBUAT', x)


def cari_gambar(p, nm):
    """Versi R didahulukan, lalu versi Python."""
    for g in (f'peta/hasil/{nm}.png', f'peta/grafik/{nm}.svg', f'{nm}.svg', f'peta/{nm}.svg', f'peta/{nm}.png'):
        if os.path.exists(p.p(g)):
            return g
    return None


def lensa(p, a):
    """Menghitung tema lewat pola kata, sebelum dan sesudah penyaringan, beserta irisannya."""
    d = p.data.get('rancangan', {}).get('lensa', [])
    if len(d) < 2:
        raise Galat('Tambahkan paling sedikit dua lensa di rancangan.json: {"kode", "nama", "pola"}, lalu jalankan rancang.')
    ids, bhs = set(p.data.get('peta', {}).get('ids', [])), p.data.get('peta', {}).get('bahasa', 'id')
    if not ids:
        raise Galat('Peta belum ada. Jalankan perintah peta lebih dulu.')
    kd, kor = [x['kode'] for x in d], p.korpus()
    cocok = {r['id']: tuple(x['kode'] for x in d if re.search(x['pola'], ' '.join(
        r[k] for k in ('judul', 'abstrak', 'kata_kunci')), re.I)) for r in kor}
    n = len(ids)
    awal, akhir = Counter(k for v in cocok.values() for k in v), Counter(k for i in ids for k in cocok[i])
    h = {'n': n, 'n_awal': len(kor), 'tema': [{'kode': x['kode'], 'nama': x['nama'], 'awal': awal[x['kode']], 'n': akhir[x['kode']],
                                              'ids': sorted(i for i in ids if x['kode'] in cocok[i])} for x in d], 'irisan': []}
    for i, x in enumerate(kd):
        for y in kd[i + 1:]:
            m = sorted(z for z in ids if x in cocok[z] and y in cocok[z])
            h['irisan'].append({'a': x, 'b': y, 'awal': sum(x in v and y in v for v in cocok.values()), 'n': len(m),
                                'harapan': round(akhir[x] * akhir[y] / n, 1), 'ids': m})
    eks = Counter(cocok[i] for i in ids if cocok[i])
    h['tanpa'] = sum(1 for i in ids if not cocok[i])
    tulis_teks(p.p('lensa.json'), json.dumps(h, ensure_ascii=False, indent=1))
    tulis_csv(p.p('lensa.csv'), ['id'] + kd, [[i] + [int(k in cocok[i]) for k in kd] for i in sorted(ids)])
    if eks:
        tulis_teks(p.p('lensa.svg'), grafik.irisan(eks, 'Irisan lensa tema (dokumen)' if bhs == 'id' else 'Theme intersections (documents)',
                                                   [(x['kode'], x['nama'], akhir[x['kode']]) for x in d]))
    p.simpan('lensa', ', '.join(f'{x["kode"]} {x["n"]}' for x in h['tema']))
    for x in h['tema']:
        print(f'{x["kode"]} {x["nama"]}: {x["awal"]} sebelum penyaringan, {x["n"]} di korpus ({100 * x["n"] / n:.1f}%)')
    for x in sorted(h['irisan'], key=lambda x: x['n'] - x['harapan']):
        print(f'{x["a"]} dan {x["b"]}: {x["n"]} (perkiraan bila acak {x["harapan"]}) {", ".join(x["ids"][:8])}')
    print(f'{h["tanpa"]} dokumen tidak masuk lensa mana pun. Pencocokan kata hanya menandai penyebutan, bukan kedalaman bahasan.')


def uji_buta(p, a):
    """Sampel acak tanpa usulan AI, untuk disaring orang. Setelah terisi, dibandingkan dengan keputusan yang dipakai."""
    f, s = p.p('uji-buta.xlsx'), {b['id']: b for b in p.saringan()}
    if not os.path.exists(f):
        n = min(len(s), max(20, math.ceil(len(s) * a.persen / 100)))
        k = {r['id']: r for r in p.korpus()}
        ids = random.Random(len(s)).sample(sorted(i for i in s if i in k), n)
        xlsx_mini.tulis(f, [('Uji buta', ['id', 'judul', 'abstrak', 'keputusan', 'kode'],
                             [[i, k[i]['judul'], k[i]['abstrak'], '', ''] for i in ids], {'judul': 50, 'abstrak': 90}, {'keputusan': ['I', 'E']})])
        p.simpan('uji-buta', f'{n} rekaman')
        print(f'{f}: {n} rekaman acak tanpa usulan AI. Orang mengisi kolom keputusan (I atau E), lalu jalankan uji-buta lagi.')
        return
    b = [(norm_putusan(x['keputusan'], 'IE'), putusan(s[x['id']]), x['id']) for x in xlsx_mini.baca(f) if x['id'] in s]
    isi = [x for x in b if x[0] and x[1]]
    if len(isi) < len(b):
        print(f'{len(b) - len(isi)} dari {len(b)} rekaman belum diisi.')
    if not isi:
        return
    kp = jaringan.kappa([x[0] for x in isi], [x[1] for x in isi])
    p.data['buta'] = {'n': len(isi), 'sama': sum(x[0] == x[1] for x in isi), 'kappa': None if kp is None else round(kp, 2),
                      'luput': sum(x[0] == 'I' and x[1] == 'E' for x in isi)}
    p.simpan('uji-buta', json.dumps(p.data['buta']))
    print(f'Uji buta: {p.data["buta"]["sama"]} dari {len(isi)} sama, kappa Cohen {p.data["buta"]["kappa"]}')
    for x in isi:
        if x[0] != x[1]:
            print(f'  BEDA {x[2]}: orang {x[0]}, sekarang {x[1]}. Bicarakan, lalu isi keputusan_akhir di saringan.xlsx.')


def alur(p):
    """Gambar alur penelitian: dari PICOC sampai celah, dengan jumlah yang sebenarnya."""
    m, x, r = p.data.get('peta'), hitung_prisma(p), p.data.get('rancangan', {})
    en = p.data.get('bahasa_naskah') == 'en'
    L = lambda i, e: e if en else i
    kd = ', '.join(q['kode'] for q in r.get('pertanyaan', []))
    v = nilai_naskah(p)
    g = p.data.get('gold')
    t = [(L('Rancangan', 'Design'), [[L('Pertanyaan dan PICOC', 'Questions and PICOC'), kd or '-'],
                                     [L('Kueri', 'Query'), 'Population, Intervention, Context'],
                                     [L('Kriteria', 'Criteria'), f'{len(r.get("kriteria", []))} {L("pasang inklusi dan eksklusi", "inclusion and exclusion pairs")}']]),
         (L('Identifikasi', 'Identification'), [[f'{x["total"]} {L("rekaman", "records")}', ', '.join(a for a, _ in x['sumber'])],
                                                [L('Dikeluarkan', 'Removed'), f'{x["duplikat"]} {L("duplikat", "duplicates")}, {sum(j for _, j in x["sebelum"])} {L("di luar batas awal", "outside limits")}']]
          + ([[L('Uji recall', 'Recall check'), f'{g[0]}/{g[1]} {L("artikel acuan", "gold papers")}']] if g else [])),
         (L('Penyaringan', 'Screening'), [[L('Judul dan abstrak', 'Titles and abstracts'), f'{x["disaring"]} {L("rekaman", "records")}'],
                                          [L('Dikeluarkan', 'Excluded'), f'{x["buang_judul"] if x["buang_judul"] is not None else "…"} {L("rekaman", "records")}']]),
         (L('Analisis', 'Analysis'), [[L('Bibliometrik', 'Bibliometrics'), f'{m["n"]} {L("dokumen", "documents")}, {m["klaster"]} {L("klaster", "clusters")}']]
          + ([[L('Lensa tema', 'Theme lenses'), ', '.join(z['kode'] for z in r['lensa'])]] if r.get('lensa') else [])
          + [[L('Telaah isi', 'Content review'), f'{v["n_ekstraksi"] or "…"} {L("studi", "studies")}' + (f', {v["n_teks"]} {L("teks penuh", "full texts")}' if v.get('n_teks') else '')]]),
         (L('Sintesis', 'Synthesis'), [[L('Celah riset dan agenda', 'Research gaps and agenda')]])]
    tulis_teks(p.p('alur.svg'), grafik.alur(t, L('Alur penelitian', 'Research workflow')))


def gambar_telaah(p):
    """Gambar dari matriks ekstraksi: sebaran nilai mutu, dan rentang untuk kolom yang isinya angka 0-1 atau persen."""
    f = p.p('ekstraksi.xlsx')
    if not os.path.exists(f):
        return
    eks, en = xlsx_mini.baca(f), p.data.get('bahasa_naskah') == 'en'
    mt, q = nilai_mutu(p, eks), p.data.get('rancangan', {}).get('mutu', [])
    if mt:
        d = [(x['kode'], x['teks'], *(sum(v[i] == z for _, v, _ in mt) for z in (1, .5, 0))) for i, x in enumerate(q)]
        tulis_teks(p.p('mutu.svg'), grafik.mutu(d, 'Quality of the included studies' if en else 'Mutu studi yang ditelaah',
                                                ('Yes', 'Partly', 'No') if en else ('Ya', 'Sebagian', 'Tidak')))
    kor = {r['id']: r for r in p.korpus()}
    for k in [k for k in (eks[0] if eks else []) if k not in MATRIKS and '(kutipan' not in k and k not in {x['kode'] for x in q}]:
        d = []
        for b in eks:
            m = re.fullmatch(r'[<>≥≤ ]*(\d+(?:[.,]\d+)?)\s*(%?)(?:\s*[–-]\s*(\d+(?:[.,]\d+)?)\s*(%?))?', str(b.get(k) or '').strip())
            if m:
                v = [float(x.replace(',', '.')) for x in (m[1], m[3] or m[1])]
                v = v if '%' in (m[2], m[4]) else [100 * x for x in v]
                if max(v) <= 100:
                    d.append((f"{naskah.sebut(kor[b['id']], '&')} ({b['tahun']})", round(min(v), 1), round(max(v), 1)))
        if len(d) >= 5 and len(d) >= .5 * len(eks):
            nm = k.replace('_', ' ')
            tulis_teks(p.p('rentang-' + re.sub(r'\W+', '-', k.lower()) + '.svg'),
                       grafik.rentang(d, f'{nm.capitalize()}, {len(d)} ' + ('studies' if en else 'studi'),
                                      'lowest to highest value reported' if en else 'nilai terendah sampai tertinggi yang dilaporkan'))


# ---------- laporan ----------
def tabel(kep, brs):
    return ('<div class="t"><table><thead><tr>' + ''.join(f'<th>{escape(k)}</th>' for k in kep) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td>{escape(str(v))}</td>' for v in b) + '</tr>' for b in brs)
            + '</tbody></table></div>')


def laporan(p, a):
    m = p.data.get('peta')
    if not m:
        raise Galat('Peta belum ada. Jalankan perintah peta lebih dulu.')
    g = lambda f: '<figure>' + open(f, encoding='utf-8').read() + '</figure>' if os.path.exists(f) else ''
    o = lambda f: g(p.p('peta', f))
    ls = [x['jumlah'] for x in p.data.get('pencarian', [])]
    kl, dok = baca_csv(p.p('peta', 'klaster.csv')), baca_csv(p.p('peta', 'dokumen.csv'))
    h = [f'<h1>{escape(a.judul)}</h1>', f'<p class="k">Dibuat {datetime.date.today().isoformat()} dari '
         f'{m["n"]} dokumen: {escape(m["cakupan"])}.</p>']
    if cap_ai(p):
        h.append(f'<p style="background:#fdecea;color:#8a1c1c;padding:12px;font-weight:bold">{cap_ai(p)}.</p>')
    if m['ingat']:
        h.append('<h2>Baca ini dulu</h2><ul>' + ''.join(f'<li>{escape(x)}</li>' for x in m['ingat']) + '</ul>')
    h.append('<h2>Pencarian dan seleksi</h2>')
    if ls:
        h.append(tabel(['Tanggal', 'Basis data', 'Kueri', 'Tahun', 'Jumlah'],
                       [[x['tanggal'], x['basis'] + ('' if x['berkas'] in str(p.data['sumber']) else ' (belum digabung)'), x['kueri'], f'{x["dari"]}-{x["sampai"]}', x['jumlah']]
                        for x in p.data['pencarian']]))
    h.append(tabel(['Berkas', 'Basis data', 'Rekaman'], [[f, b, j] for b, j, f in p.data['sumber']]))
    if p.data.get('gold'):
        h.append('<p>Artikel gold yang tertangkap: %d dari %d.</p>' % tuple(p.data['gold']))
    if os.path.exists(p.p('saringan.xlsx')):
        x = hitung_prisma(p)
        h.append('<figure>' + gambar.prisma(x, m['bahasa']) + '</figure>')
        if x['masalah']:
            h.append('<p>Yang belum selesai:</p><ul>' + ''.join(f'<li>{escape(z)}</li>' for z in x['masalah']) + '</ul>')
    h.append('<h2>Gambaran bidang</h2>')
    lint = f'{100 * m["lintas_negara"] / m["n_negara"]:.0f}% dari {m["n_negara"]}' if m['n_negara'] else 'tidak ada data'
    h.append(tabel(['Ukuran', 'Nilai'], [
        ['Dokumen', m['n']], ['Rentang tahun', '-'.join(map(str, m['tahun']))], ['Sumber', m['sumber']],
        ['Penulis', m['penulis']], ['Referensi unik', m['referensi_unik']],
        ['Dokumen dengan penulis lintas negara', lint]]))
    G2 = lambda *n: [g(p.p('peta', 'grafik', x + '.svg')) for x in n]
    h += G2('produksi-tahunan', 'sitasi-tahunan', 'sumber-teratas', 'bradford', 'penulis-teratas', 'lotka', 'institusi-teratas',
            'negara-scp-mcp', 'negara-waktu', 'tiga-bidang')
    top = sorted(dok, key=lambda x: -int(x['sitasi'] or 0))[:10]
    h.append('<h3>Dokumen paling banyak dikutip</h3>' + tabel(
        ['Dokumen', 'Tahun', 'Sitasi', 'Sitasi ternormalisasi', 'Dikutip dalam korpus'],
        [[x['judul'], x['tahun'], x['sitasi'], x['sitasi_ternormalisasi'], x['dikutip_dalam_korpus']] for x in top]))
    h += G2('dokumen-tersitasi-lokal', 'rujukan-teratas', 'ko-sitasi', 'kolaborasi-penulis', 'kolaborasi-negara')
    h += ['<h2>Tema kata kunci</h2>'] + G2('kata-teratas', 'pertumbuhan-kata', 'tren-topik', 'jaringan-kata') + [o('gambar-4-kata-kunci.svg'), o('gambar-5-tematik.svg'),
          '<p class="k">Letak pada peta tematik memakai peringkat, bukan nilai mutlak. Nilainya ada di tema.csv.</p>',
          g(p.p('lensa.svg')), '<h2>Klaster dokumen</h2>', o('gambar-6-klaster-tahun.svg')]
    jd = {x['id']: x['judul'] for x in dok}
    for x in kl:
        h.append(f'<h3>{x["klaster"]}. {escape(x["nama"] or "Belum dinamai")}</h3><p>{x["dokumen"]} dokumen, tahun median '
                 f'{x["tahun_median"]}. Kata khas: {escape(x["kata_khas"])}.</p><ul>'
                 + ''.join(f'<li>{escape(jd.get(i, i))} <span class="k">{i}</span></li>' for i in bagi(x['dokumen_inti']))
                 + '</ul>')
    nk = 'kata kunci penulis' if m['medan_kata'] == 'kata_kunci' else 'kata kunci buatan basis data'
    h.append('<h2>Metode</h2><p>Klaster dokumen dihitung dari kopling bibliografis dengan bobot kosinus dan algoritma '
             f'Louvain, resolusi {m["resolusi"]}, ukuran klaster minimal {m["min_klaster"]}, terbaik dari beberapa '
             f'ulangan acak dengan benih tetap. {m["digabung"]} klaster kecil digabung ke klaster terdekat; '
             f'{m["tanpa"]} dokumen tidak masuk klaster. Modularitas {m["modularitas"]}, kestabilan antarulangan '
             f'{m["stabil"]}. Referensi tersedia pada {m["n_referensi"]} dokumen. Tema dihitung dari {nk} yang muncul '
             f'di minimal {m["min_kata"]} dokumen ({m["kata_dipakai"]} kata), dengan indeks ekuivalensi. '
             f'Tesaurus: {escape(m["tesaurus"] or "tidak dipakai, hanya penyatuan varian ejaan")}. Sitasi '
             'ternormalisasi adalah sitasi dibagi rata-rata sitasi dokumen seangkatan dalam korpus ini.</p>')
    gaya = ('body{font:16px/1.55 Arial,sans-serif;color:#191919;background:#fff;max-width:860px;margin:32px auto;'
            'padding:0 16px}h1{font-size:26px;line-height:1.25}h2{margin-top:40px;font-size:20px}h3{font-size:16px}'
            'figure{margin:20px 0}svg{max-width:100%;height:auto}.t{overflow-x:auto}table{border-collapse:collapse;'
            'font-size:14px;margin:12px 0}th,td{border-bottom:1px solid #ddd;padding:6px 12px 6px 0;text-align:left;'
            'vertical-align:top;overflow-wrap:break-word}.k{color:#666}')
    tulis_teks(p.p('laporan.html'), f'<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" '
               f'content="width=device-width,initial-scale=1"><title>{escape(a.judul)}</title><style>{gaya}</style></head>'
               f'<body>{"".join(h)}</body></html>')
    p.simpan('laporan', a.judul)
    print(p.p('laporan.html'))


# ---------- mode dan status ----------
def mode(p, a):
    if a.pilihan == 'ai' and not any(b.get('usulan_ai') for b in p.saringan()):
        raise Galat('Belum ada usulan AI di saringan.xlsx. Jalankan perintah usulan lebih dulu.')
    p.data['mode'] = a.pilihan
    p.simpan('mode', a.pilihan)
    print(cap_ai(p) or 'Hanya keputusan orang yang dipakai.')
    print('Jalankan peta lagi supaya petanya mengikuti.')


def status(p, a):
    ada = lambda *f: os.path.exists(p.p(*f))
    h = ringkas(p) if ada('saringan.xlsx') else None
    kl = baca_csv(p.p('peta', 'klaster.csv')) if ada('peta', 'klaster.csv') else []
    usul = sum(1 for b in h['baris'] if b.get('usulan_ai')) if h else 0
    eks = xlsx_mini.baca(p.p('ekstraksi.xlsx')) if ada('ekstraksi.xlsx') else []
    terisi = sum(1 for b in eks if any(v for k, v in b.items() if k not in MATRIKS))
    peta_baru = p.data.get('peta') and h and set(p.data['peta']['ids']) == {
        b['id'] for b in h['baris'] if putusan(b) == 'I'}
    langkah = [
        ('Rancangan dan protokol', ada('protokol.md'), 'isi rancangan.json (contoh di references/protokol.md), jalankan rancang, minta persetujuan'),
        ('Pencarian dan gabung', ada('korpus.csv'), 'cari, lalu gabung'),
        ('Uji recall', bool(p.data.get('gold')), 'gold gold.txt'),
        ('Lembar penyaringan', bool(h) and h['n'] == p.data.get('korpus'), 'saring'),
        ('Usulan AI', bool(h) and usul == h['n'], f'usulan ({usul} dari {h["n"] if h else 0} sudah)'),
        ('Keputusan penyaringan', bool(h) and not h['belum'] and not h['konflik'], 'orang mengisi saringan.xlsx, atau mode ai'),
        ('Peta', bool(peta_baru), 'peta'),
        ('Grafik', bool(p.data.get('grafik_r')) or bool(peta_baru) and not shutil.which('Rscript'), 'grafik'),
        ('Lensa tema', ada('lensa.json') or not p.data.get('rancangan', {}).get('lensa'), 'lensa'),
        ('Nama klaster', bool(kl) and all(x['nama'] for x in kl), 'nama'),
        ('Artikel terpilih', bool(p.data.get('pilih') or eks), 'pilih'),
        ('Ekstraksi', bool(eks) and terisi == len(eks), f'teks, nilai-teks, matriks, isi ({terisi} dari {len(eks)} studi terisi)'),
        ('Celah riset', ada('celah.json'), 'celah'),
        ('Draf', ada('draf.md'), 'draf'),
        ('Naskah', ada('naskah.md') and '[TULIS' not in open(p.p('naskah.md'), encoding='utf-8').read(),
         'tulis semua bagian [TULIS] di draf.md, lalu susun')]
    for n, ok, _ in langkah:
        print(('SELESAI  ' if ok else 'BELUM    ') + n)
    print('Berikutnya:', next((c for _, ok, c in langkah if not ok), 'periksa naskah bersama penulis'))
    if cap_ai(p):
        print(cap_ai(p))


# ---------- teks penuh dan ekstraksi ----------
def teks(p, a):
    pil = terpilih(p)
    if not pil:
        raise Galat('Belum ada artikel terpilih. Jalankan peta dan pilih lebih dulu.')
    baris, unduh, rek = [], Counter(), [r for r in p.korpus() if r['id'] in pil]
    txt = lambda i: p.p('teks', i + '.txt')
    if a.unduh:
        cari_t = [r for r in rek if r['doi'] and not os.path.exists(txt(r['id']))]
        try:
            h = impor.teks_pmc([r['doi'] for r in cari_t]) if cari_t else {}
        except impor.LayananGagal as e:
            h = {}
            print('PERHATIAN: PubMed Central tidak bisa diperiksa:', e)
        for r in cari_t:
            if len(h.get(r['doi'], '')) > 5000:
                os.makedirs(p.p('teks'), exist_ok=True)
                tulis_teks(txt(r['id']), h[r['doi']])
    for r in rek:
        f, st = p.p('teks', r['id'] + '.pdf'), ''
        if os.path.exists(txt(r['id'])):
            st = 'teks siap dibaca'
        elif os.path.exists(f):
            st = 'PDF ada'
        elif not r['pdf'].startswith('https://') and not r['pdf'].startswith('http://'):
            st = 'cari lewat perpustakaan'
        elif a.unduh:
            try:
                b = impor.unduh(r['pdf'])
                if b[:1024].lstrip()[:5] != b'%PDF-':
                    raise ValueError('bukan PDF')
                os.makedirs(p.p('teks'), exist_ok=True)
                with open(f, 'wb') as w:
                    w.write(b)
                st = 'PDF terunduh'
            except (OSError, ValueError) as e:
                st = f'gagal: {str(e)[:60]}'
        else:
            st = 'akses terbuka'
        unduh[st.split(':')[0]] += 1
        baris.append([r['id'], st, r['judul'], f"https://doi.org/{r['doi']}" if r['doi'] else r['url'], r['pdf']])
    tulis_csv(p.p('teks-penuh.csv'), ['id', 'status', 'judul', 'tautan', 'pdf_terbuka'], baris)
    p.simpan('teks', '; '.join(f'{k} {v}' for k, v in unduh.items()))
    print(f'{p.p("teks-penuh.csv")}: ' + ', '.join(f'{k} {v}' for k, v in unduh.most_common()))
    if unduh['PDF ada'] + unduh['PDF terunduh']:
        print('PDF perlu diubah menjadi teks/<id>.txt (misalnya dengan pdftotext -layout) supaya kutipannya bisa diperiksa.')


def nilai_teks(p, a):
    """Penilaian kelayakan teks penuh oleh Claude: CSV id,putusan,kode,dasar. Tanpa teks berarti TD."""
    baris, pil, tolak, n = p.saringan(), terpilih(p), [], Counter()
    peta = {b['id']: b for b in baris}
    ada = lambda i: os.path.exists(p.p('teks', i + '.txt'))
    kode = {k['kode'] for k in p.data.get('rancangan', {}).get('kriteria', [])}
    for i in pil:
        if i in peta and not ada(i):
            peta[i].update(teks_ai='TD', alasan_teks_ai='', dasar_teks_ai='')
            n['TD'] += 1
    for u in baca_csv(a.berkas):
        i, v, d, k = u.get('id', ''), norm_putusan(u.get('putusan'), ('I', 'E')), (u.get('dasar') or '').strip(), (u.get('kode') or '').strip()
        if i not in pil or i not in peta:
            tolak.append((i, 'bukan artikel terpilih'))
        elif not ada(i):
            tolak.append((i, f'teks/{i}.txt belum ada'))
        elif not v or v == 'E' and (k not in kode if kode else not k):
            tolak.append((i, 'putusan harus I, atau E dengan kode kriteria'))
        elif len(kunci(d)) < 8 or kunci(d) not in kunci(impor.baca_teks(p.p('teks', i + '.txt'))):
            tolak.append((i, 'dasar bukan kutipan dari teks penuh'))
        else:
            peta[i].update(teks_ai=v, alasan_teks_ai=k if v == 'E' else '', dasar_teks_ai=d)
            n[v] += 1
    tulis_saringan(p, baris)
    p.simpan('nilai-teks', f'I {n["I"]}, E {n["E"]}, TD {n["TD"]}, ditolak {len(tolak)}')
    belum = [i for i in pil if ada(i) and not peta.get(i, {}).get('teks_ai')]
    print(f'Penilaian AI: masuk {n["I"]}, keluar {n["E"]}, teks tidak diperoleh {n["TD"]}, belum dinilai {len(belum)}')
    print('Berlaku hanya pada mode ai. Kolom teks_penuh diisi orang.')
    for i, x in tolak[:30]:
        print(f'  DITOLAK {i}: {x}')


def isi(p, a):
    """Setiap nilai harus membawa kutipan yang benar-benar ada di abstrak, atau di teks/<id>.txt."""
    f = p.p('ekstraksi.xlsx')
    if not os.path.exists(f):
        raise Galat('ekstraksi.xlsx belum ada. Jalankan perintah matriks lebih dulu.')
    baris, kor = xlsx_mini.baca(f), {r['id']: r for r in p.korpus()}
    kep = list(baris[0])
    if 'diisi_dari' not in kep:
        kep.append('diisi_dari')
    peta_b, tolak, n = {b['id']: b for b in baris}, [], 0
    for u in baca_csv(a.berkas):
        i, k, v, q, s = (str(u.get(x) or '').strip() for x in ('id', 'kolom', 'nilai', 'kutipan', 'asal'))
        s = s.lower() or 'abstrak'
        b = peta_b.get(i)
        qa = k in {x['kode'] for x in p.data.get('rancangan', {}).get('mutu', [])}
        lapor = kunci(v) == kunci('tidak dilaporkan') or qa and v == '0'
        if not b:
            tolak.append((i, 'id tidak ada di ekstraksi.xlsx'))
            continue
        if k not in kep or k in MATRIKS or k.endswith('(kutipan, hlm.)') or k == 'diisi_dari':
            tolak.append((i, f'kolom "{k}" tidak ada'))
            continue
        if qa and v.replace(',', '.') not in ('0', '0.5', '1'):
            tolak.append((i, f'{k}: nilai mutu harus 0, 0.5, atau 1'))
            continue
        if s == 'abstrak':
            sumber = kor[i]['judul'] + ' ' + kor[i]['abstrak']
        elif os.path.exists(p.p('teks', i + '.txt')):
            sumber = impor.baca_teks(p.p('teks', i + '.txt'))
        else:
            tolak.append((i, f'teks/{i}.txt belum ada, kutipan tidak bisa diperiksa'))
            continue
        if not v or not lapor and (len(kunci(q)) < 8 or kunci(q) not in kunci(sumber)):
            tolak.append((i, f'{k}: kutipan tidak ditemukan di {s}'))
            continue
        kq = f'{k} (kutipan, hlm.)'
        if b.get(k):
            tolak.append((i, f'{k}: sudah terisi, tidak ditimpa. Kosongkan selnya dulu bila memang salah'))
            continue
        b[k] = v
        if kq in kep:
            b[kq] = q
        asal = set(bagi(b.get('_baru', ''))) | {f'AI, {s}'}
        b['_baru'] = '; '.join(sorted(asal))
        n += 1
    for b in baris:
        if b.get('_baru'):
            b['diisi_dari'] = '; '.join(sorted(set(bagi(b.get('diisi_dari', ''))) | set(bagi(b.pop('_baru')))))
    cadangkan(f)
    xlsx_mini.tulis(f, [('Ekstraksi', kep, [[b.get(k, '') for k in kep] for b in baris],
                         {'judul': 44, 'penulis': 26, 'tahun': 7, 'klaster': 8, 'id': 10,
                          **{k: 26 for k in kep[len(MATRIKS):]}}, {})])
    p.simpan('isi', f'{n} diterima, {len(tolak)} ditolak')
    print(f'{n} isian dimasukkan, {len(tolak)} ditolak')
    for i, s in tolak[:30]:
        print(f'  DITOLAK {i}: {s}')


# ---------- celah riset ----------
def celah(p, a):
    m = p.data.get('peta')
    if not m:
        raise Galat('Peta belum ada. Jalankan perintah peta lebih dulu.')
    if not os.path.exists(p.p('peta', 'kata_dokumen.json')):
        raise Galat('Peta dibuat oleh versi lama. Jalankan perintah peta lagi.')
    ids, kd = set(m['ids']), baca_json(p.p('peta', 'kata_dokumen.json'))
    rek = [r for r in p.korpus() if r['id'] in ids]
    kd = {r['id']: kd.get(r['id'], []) for r in rek}
    dok = {x['id']: x for x in baca_csv(p.p('peta', 'dokumen.csv'))}
    kl = {int(x['klaster']): x for x in baca_csv(p.p('peta', 'klaster.csv'))}
    nk = lambda c: kl[c]['nama'] or ', '.join(bagi(kl[c]['kata_khas'])[:2])
    kata, lab = list(kd.values()), [int(dok[r['id']]['klaster']) for r in rek]
    fk = Counter(k for d in kata for k in d)
    ref = [{k for x in r[m['referensi']].split(PISAH_REF) if x for k in [kunci_referensi(x)] if k} for r in rek]
    _, bobot = jaringan.kopling(ref)
    h = {'n': len(rek), 'pasangan': cl.pasangan_kata(kata, fk),
         'klaster': cl.jembatan(lab, bobot, [r['id'] for r in rek]) if len(kl) > 1 else [],
         'pernyataan': cl.pernyataan(rek), 'silang': []}
    batas, h['naik'], h['turun'] = cl.arah(rek, kata, fk)
    h['batas_tahun'] = batas
    for x in h['klaster']:
        x['nama'] = [nk(c) for c in x['klaster']]
    eks = xlsx_mini.baca(p.p('ekstraksi.xlsx')) if os.path.exists(p.p('ekstraksi.xlsx')) else []
    for s in a.silang or []:
        k = [x.strip() for x in s.split(',')]
        if len(k) != 2 or not eks or any(x not in eks[0] for x in k):
            raise Galat(f'--silang "{s}": perlu dua kolom yang ada di ekstraksi.xlsx')
        h['silang'].append(cl.matriks_kosong(eks, *k))
    # hitung ulang di OpenAlex: pasangan yang jarang di korpus belum tentu jarang di luar
    ptj = [x for x in p.data.get('pencarian', [])]
    kon = a.konteks or (ptj[-1]['kueri'] if ptj else '')
    kon = f'({kon})' if kon else ''
    lo, hi = m['tahun']
    if not a.tanpa_cek and h['pasangan']:
        try:
            for x in h['pasangan']:
                q = f'"{x["a"]}" AND "{x["b"]}"'
                x['openalex_konteks'] = impor.jumlah_openalex(f'{kon} AND {q}', lo, hi) if kon else None
                x['openalex_umum'] = impor.jumlah_openalex(q, lo, hi)
                o = x['openalex_umum'] if x['openalex_konteks'] is None else x['openalex_konteks']
                x['kesan'] = 'kemungkinan bukan celah' if o >= max(10, 3 * x['harapan']) else 'layak ditelusuri'
            h['dicek'] = datetime.date.today().isoformat()
        except impor.LayananGagal as e:
            print('PERHATIAN: hitung ulang OpenAlex gagal:', e)
    h['konteks'] = kon
    for q in a.cek or []:
        x = {'kueri': q, 'jumlah': impor.jumlah_openalex(q, lo, hi), 'tahun': [lo, hi],
             'tanggal': datetime.date.today().isoformat()}
        lama = next((y for y in p.data.setdefault('cek', []) if y['kueri'] == q), None)
        lama.update(x) if lama else p.data['cek'].append(x)
    h['cek'] = p.data.get('cek', [])
    tulis_teks(p.p('celah.json'), json.dumps(h, ensure_ascii=False, indent=1))
    b = ['# Bukti untuk celah riset', '', f'Dihitung dari {len(rek)} dokumen. Ini kandidat, bukan kesimpulan.', '',
         '## Topik yang sama-sama sering, tetapi jarang bertemu', '',
         '| Topik A | Topik B | Bersama | Harapan bila acak | OpenAlex, dalam bidang | OpenAlex, semua bidang | Kesan |',
         '| --- | --- | --- | --- | --- | --- | --- |']
    c = lambda v: 'belum dicek' if v is None else v
    b += [f'| {x["a"]} ({x["n_a"]}) | {x["b"]} ({x["n_b"]}) | {x["bersama"]} | {x["harapan"]} | '
          f'{c(x.get("openalex_konteks"))} | {c(x.get("openalex_umum"))} | {c(x.get("kesan"))} |' for x in h['pasangan']]
    b += ['', '## Klaster yang jarang berbagi rujukan', '',
          'Rasio di bawah 1 berarti kaitannya lebih sedikit daripada perkiraan.', '',
          '| Klaster | Klaster | Rasio | Dokumen penghubung |', '| --- | --- | --- | --- |']
    b += [f'| {x["nama"][0]} | {x["nama"][1]} | {x["rasio"]} | {", ".join(x["penghubung"]) or "tidak ada"} |'
          for x in h['klaster']]
    if batas:
        for t, j in (('naik', 'Topik yang porsinya naik'), ('turun', 'Topik yang porsinya turun')):
            b += ['', f'## {j} sejak {batas}', '', '| Topik | Sebelum | Sejak | Selisih porsi (poin) |',
                  '| --- | --- | --- | --- |']
            b += [f'| {x["kata"]} | {x["awal"]} | {x["akhir"]} | {x["selisih"]} |' for x in h[t]]
    for s in h['silang']:
        b += ['', f'## {s["kolom"][0]} × {s["kolom"][1]}', '', '| | ' + ' | '.join(s['lajur']) + ' |',
              '| --- ' * (len(s['lajur']) + 1) + '|']
        b += [f'| {x} | ' + ' | '.join(map(str, v)) + ' |' for x, v in zip(s['baris'], s['sel'])]
    if h['cek']:
        b += ['', '## Uji tambahan di OpenAlex', '', '| Token | Kueri | Tahun | Tanggal | Jumlah |', '| --- | --- | --- | --- | --- |']
        b += [f'| cek{i} | {x["kueri"]} | {lo}-{hi} | {x["tanggal"]} | {x["jumlah"]} |' for i, x in enumerate(h['cek'], 1)]
    b += ['', '## Kalimat penulis tentang keterbatasan dan penelitian lanjutan', '']
    b += [f'- {x["id"]} ({x["tahun"]}): "{x["kalimat"]}"' for x in h['pernyataan']] or ['Tidak ditemukan di abstrak.']
    tulis_teks(p.p('celah-bukti.md'), '\n'.join(b) + '\n')
    p.simpan('celah', f'{len(h["pasangan"])} pasangan, {len(h["klaster"])} pasangan klaster, '
                      f'{len(h["pernyataan"])} kalimat')
    print(f'{p.p("celah-bukti.md")}: {len(h["pasangan"])} pasangan topik'
          f'{" (dihitung ulang di OpenAlex)" if h.get("dicek") else " (belum dihitung ulang di OpenAlex)"}, '
          f'{len(h["klaster"])} pasangan klaster, {len(h["pernyataan"])} kalimat keterbatasan, '
          f'{sum(len(s["kosong"]) for s in h["silang"])} sel kosong')


# ---------- draf dan naskah ----------
def nilai_naskah(p):
    """Semua angka yang boleh dipakai di naskah. None berarti belum tersedia."""
    m, x = p.data.get('peta'), hitung_prisma(p)
    if not m:
        raise Galat('Peta belum ada. Jalankan perintah peta lebih dulu.')
    r = ringkas(p)
    kl = baca_csv(p.p('peta', 'klaster.csv'))
    gd, sar = p.data.get('gold'), r['baris']
    v = {'n_ditemukan': x['total'], 'n_duplikat': x['duplikat'], 'n_kriteria_awal': sum(j for _, j in x['sebelum']),
         'n_disaring': x['disaring'], 'n_keluar_judul': x['buang_judul'], 'n_dipetakan': m['n'],
         'n_dicari': x['dicari'], 'n_tak_dapat': x['tak_dapat'], 'n_dinilai': x['dinilai'],
         'n_keluar_penuh': x['buang_penuh'], 'n_masuk': x['masuk'], 'basis_data': ', '.join(a for a, _ in x['sumber']),
         'tahun_awal': m['tahun'][0], 'tahun_akhir': m['tahun'][1], 'n_sumber': m['sumber'], 'n_penulis': m['penulis'],
         'n_negara': m['negara'], 'n_referensi': m['referensi_unik'], 'n_klaster': m['klaster'],
         'n_tanpa_klaster': m['tanpa'], 'modularitas': f'{m["modularitas"]:.2f}', 'kestabilan': f'{m["stabil"]:.2f}',
         'resolusi': m['resolusi'], 'min_kata': m['min_kata'], 'n_kata': m['kata_dipakai'],
         'persen_lintas_negara': f'{100 * m["lintas_negara"] / m["n_negara"]:.0f}%' if m['n_negara'] else None,
         'kappa': f'{r["kappa"]:.2f}' if r['kappa'] is not None else None,
         'gold_dapat': gd[0] if gd else None, 'gold_total': gd[1] if gd else None,
         'n_usulan_ai': sum(1 for b in sar if b.get('usulan_ai')) or None,
         'n_diputuskan_ai': sum(1 for b in sar if pakai_ai(b)),
         'n_ai_sama': sum(u == w for u, w in r['ai']) if r['ai'] else None, 'n_ai_dibanding': len(r['ai']) or None,
         'n_ai_luput': sum(1 for u, w in r['ai'] if w == 'I' and u == 'E') if r['ai'] else None}
    if p.data.get('mode') == 'ai' and v['n_diputuskan_ai'] == r['n']:
        v['kappa'] = None
    for c in kl:
        for k, s in (('nama', c['nama'] or None), ('n', c['dokumen']), ('tahun', c['tahun_median']),
                     ('kata', c['kata_khas'].replace(';', ','))):
            v[f'klaster{c["klaster"]}.{k}'] = s
    v.update({f'cek{i}': x['jumlah'] for i, x in enumerate(p.data.get('cek', []), 1)})
    eks = xlsx_mini.baca(p.p('ekstraksi.xlsx')) if os.path.exists(p.p('ekstraksi.xlsx')) else []
    kol = [k for k in (eks[0] if eks else []) if k not in MATRIKS and '(kutipan' not in k and k != 'diisi_dari']
    v['n_ekstraksi'] = sum(1 for b in eks if any(b.get(k) for k in kol)) or None
    v['n_teks'] = sum('AI, teks' in (b.get('diisi_dari') or '') for b in eks) or None
    v['n_abstrak'] = v['n_ekstraksi'] - (v['n_teks'] or 0) if v['n_ekstraksi'] else None
    dk = baca_csv(p.p('peta', 'dokumen.csv'))
    v.update({f'tahun.{t}': j for t, j in Counter(x['tahun'] for x in dk).items()})
    for i, (nm, j) in enumerate(((x['sumber'], x['dokumen']) for x in baca_csv(p.p('peta', 'sumber.csv'))[:5]), 1):
        v.update({f'sumber{i}.nama': nm, f'sumber{i}.n': j})
    v.update({f'lokal.{x["id"]}': x['dikutip_dalam_korpus'] for x in dk})
    if os.path.exists(p.p('celah.json')):
        cj, sl = baca_json(p.p('celah.json')), lambda s: re.sub(r'\W+', '_', s.strip().lower()).strip('_')
        v['tren.batas'] = cj.get('batas_tahun')
        for x in cj.get('naik', []) + cj.get('turun', []):
            v.update({f'tren.{sl(x["kata"])}.awal': x['awal'], f'tren.{sl(x["kata"])}.akhir': x['akhir']})
        for x in cj.get('silang', []):
            v.update({f'silang.{sl(b)}.{sl(c)}': j for b, brs in zip(x['baris'], x['sel']) for c, j in zip(x['lajur'], brs)})
    v['rasio_kueri'] = f'{100 * r["I"] / r["n"]:.0f}%' if r['n'] else None
    v['tanggal_cari'] = max((x['tanggal'] for x in p.data.get('pencarian', [])), default=None)
    bs = p.data.get('bola')
    if bs:
        v.update(bola_inti=bs['inti'], bola_terkait=bs['terkait'], bola_baru=bs['baru'])
    bt = p.data.get('buta')
    if bt:
        v.update(buta_n=bt['n'], buta_sama=bt['sama'], buta_kappa=bt['kappa'], buta_luput=bt['luput'])
    v['versi_bibliometrix'] = v['versi_r'] = None
    if p.data.get('grafik_r'):
        v['versi_bibliometrix'], v['versi_r'] = p.data['grafik_r']['bibliometrix'], p.data['grafik_r']['r'].split(' (')[0]
    if os.path.exists(p.p('lensa.json')):
        ln = baca_json(p.p('lensa.json'))
        v['lensa.tanpa'] = ln['tanpa']
        for x in ln['tema']:
            v.update({f'lensa.{x["kode"]}.n': x['n'], f'lensa.{x["kode"]}.persen': f'{100 * x["n"] / ln["n"]:.1f}%'})
        for x in ln['irisan']:
            v.update({f'lensa.{x["a"]}x{x["b"]}.n': x['n'], f'lensa.{x["a"]}x{x["b"]}.persen': f'{100 * x["n"] / ln["n"]:.1f}%',
                      f'lensa.{x["a"]}x{x["b"]}.harapan': x['harapan']})
    mt = nilai_mutu(p, eks)
    if mt:
        t = [x for _, _, x in mt]
        v.update(mutu_n=len(t), mutu_rata=f'{sum(t) / len(t):.1f}', mutu_maks=len(p.data['rancangan']['mutu']),
                 mutu_rendah=sum(x < len(p.data['rancangan']['mutu']) / 2 for x in t), mutu_min=f'{min(t):g}', mutu_tinggi=f'{max(t):g}')
    sl = lambda s: re.sub(r'\W+', '_', s.strip().lower()).strip('_')
    for k in kol:                               # hitung.<kolom>.<nilai>, untuk kolom yang nilainya berulang
        f = Counter(sl(y) for b in eks for y in {z.strip().lower() for z in (b.get(k) or '').split(';')} if y)
        if f and len(f) <= 12:
            v.update({f'hitung.{sl(k)}.{y}': j for y, j in f.items()})
    return v


def nilai_mutu(p, eks):
    """[(id, [nilai tiap butir], total)] untuk studi yang semua butir mutunya sudah dinilai"""
    q = [x['kode'] for x in p.data.get('rancangan', {}).get('mutu', [])]
    f = lambda s: float(str(s).replace(',', '.'))
    return [(b['id'], [f(b[k]) for k in q], sum(f(b[k]) for k in q)) for b in eks if q and all(str(b.get(k) or '') != '' for k in q)]


def tabel_naskah(p, nm, bhs, tanda):
    id_ = bhs == 'id'
    rc = p.data.get('rancangan', {})
    semua = {**rujukan_luar(p), **{r['id']: r for r in p.korpus()}}
    dari_doi = {r['doi']: i for i, r in semua.items() if r['doi']}
    eks = xlsx_mini.baca(p.p('ekstraksi.xlsx')) if os.path.exists(p.p('ekstraksi.xlsx')) else []
    if nm == 'picoc':
        N = dict(zip(ASPEK, ('Populasi', 'Intervensi', 'Pembanding', 'Luaran', 'Konteks') if id_ else (
            'Population', 'Intervention', 'Comparison', 'Outcome', 'Context')))
        k = ['Unsur', 'Batasan', 'Istilah dalam kueri'] if id_ else ['Element', 'Definition', 'Query terms']
        return susun_tabel(k, [[N[x], rc['picoc'][x]['isi'], ', '.join(rc['picoc'][x].get('istilah', [])) if x in KUERI else (
            'Tidak dipakai' if id_ else 'Not used')] for x in ASPEK] if rc else [], nm)
    if nm == 'kriteria':
        k = ['Aspek', 'Inklusi', 'Eksklusi', 'Kode'] if id_ else ['Aspect', 'Inclusion', 'Exclusion', 'Code']
        return susun_tabel(k, [[x['aspek'], x['masuk'], x['keluar'], x['kode']] for x in rc.get('kriteria', [])], nm)
    if nm == 'pertanyaan':
        k = ['Kode', 'Pertanyaan', 'Analisis', 'Alat'] if id_ else ['Code', 'Question', 'Analysis', 'Tool']
        return susun_tabel(k, [[x['kode'], x['teks'], x.get('analisis') or x.get('jenis', ''), x.get('alat', '')] for x in rc.get('pertanyaan', [])], nm)
    if nm == 'kueri':
        return susun_tabel(['Basis data', 'Kueri'] if id_ else ['Database', 'Query'], [[x, y] for x, y in p.data.get('kueri', {}).items()], nm)
    if nm == 'tinjauan':
        k = ['Tinjauan', 'Cakupan', 'Yang belum dijawab'] if id_ else ['Review', 'Scope', 'Not addressed']
        return susun_tabel(k, [[f'[@{dari_doi[d]}]' if d in dari_doi else f'[TULIS: jalankan rujuk {d}]', x['cakupan'], x['celah']]
                               for x in rc.get('tinjauan', []) for d in [impor.rapikan_doi(x['doi'])]], nm)
    if nm == 'gold':
        k = ['Artikel acuan', 'Tertangkap'] if id_ else ['Gold paper', 'Retrieved']
        return susun_tabel(k, [[f'[@{dari_doi[d]}]' if d in dari_doi else x, ('Ya' if y else 'Tidak') if id_ else ('Yes' if y else 'No')]
                               for x, y in p.data.get('gold_rinci', []) for d in [impor.rapikan_doi(x)]], nm)
    if nm == 'mutu_butir':
        return susun_tabel(['Kode', 'Butir penilaian'] if id_ else ['Code', 'Item'], [[x['kode'], x['teks']] for x in rc.get('mutu', [])], nm)
    if nm == 'mutu':
        q = [x['kode'] for x in rc.get('mutu', [])]
        return susun_tabel([('Studi' if id_ else 'Study')] + q + ['Total'], [[f'[@{i}]'] + [f'{x:g}' for x in v] + [
            f'{t:g}' + (' *' if t < len(q) / 2 else '')] for i, v, t in sorted(nilai_mutu(p, eks), key=lambda x: -x[2])], nm)
    if nm == 'lensa':
        if not os.path.exists(p.p('lensa.json')):
            return susun_tabel([], [], nm)
        h = baca_json(p.p('lensa.json'))
        k = ['Lensa', f'Sebelum penyaringan (n = {h["n_awal"]})', f'Korpus (n = {h["n"]})', 'Bagian', 'Perkiraan bila acak'] if id_ else [
            'Lens', f'Before screening (n = {h["n_awal"]})', f'Corpus (n = {h["n"]})', 'Share', 'Expected if independent']
        return susun_tabel(k, [[f'{x["kode"]} {x["nama"]}', x['awal'], x['n'], f'{100 * x["n"] / h["n"]:.1f}%', '-'] for x in h['tema']] + [
            [f'{x["a"]} × {x["b"]}', x['awal'], x['n'], f'{100 * x["n"] / h["n"]:.1f}%', x['harapan']] for x in h['irisan']], nm)
    if nm == 'pengaturan':
        m = p.data['peta']
        k = ['Analisis', 'Satuan', 'Pengaturan'] if id_ else ['Analysis', 'Unit', 'Settings']
        L = lambda i, e: i if id_ else e
        b = [[L('Kopling bibliografis', 'Bibliographic coupling'), L('Dokumen', 'Documents'), L(f'Bobot kosinus; Louvain, resolusi {m["resolusi"]}; klaster minimal {m["min_klaster"]} dokumen',
              f'Cosine weights; Louvain, resolution {m["resolusi"]}; minimum cluster size {m["min_klaster"]}')],
             [L('Kemunculan bersama', 'Co-occurrence'), L('Kata kunci', 'Keywords'), L(f'Muncul di minimal {m["min_kata"]} dokumen; indeks ekuivalensi; tesaurus: {"ya" if m["tesaurus"] else "tidak"}',
              f'At least {m["min_kata"]} documents; equivalence index; thesaurus: {"yes" if m["tesaurus"] else "no"}')]]
        if any(cari_gambar(p, f'vosviewer-{x}') for x in ('dokumen', 'kata', 'ko-sitasi', 'negara')):
            b.append([L('Tampilan jaringan', 'Network display'), L('Dokumen, kata kunci, rujukan, negara', 'Documents, keywords, references, countries'),
                      L('Tata letak VOSviewer Online; klaster dari algoritma Louvain', 'VOSviewer Online layout; Louvain clusters')])
        if p.data.get('grafik_r'):
            b += [[L('Peta tematik dan evolusi tema', 'Thematic map and evolution'), L('Kata kunci', 'Keywords'), f'bibliometrix {p.data["grafik_r"]["bibliometrix"]}; Louvain; ' + L('250 kata teratas', 'top 250 terms')],
                  [L('Ko-sitasi', 'Co-citation'), L('Rujukan', 'References'), L('Dikutip minimal 3 dokumen; 40 rujukan teratas; Louvain', 'Cited by at least 3 documents; top 40; Louvain')],
                  [L('Deteksi lonjakan', 'Burst detection'), L('Kata kunci', 'Keywords'), L('Automaton dua keadaan Kleinberg, s = 2, gamma = 1, kemunculan minimal 3', 'Kleinberg two-state automaton, s = 2, gamma = 1, minimum 3 occurrences')]]
        if rc.get('lensa'):
            b.append([L('Lensa tema', 'Theme lenses'), L('Judul, abstrak, kata kunci', 'Title, abstract, keywords'), L('Pola kata di Lampiran', 'Regular expressions in the Appendix')])
        return susun_tabel(k, b, nm)
    if nm == 'pola_lensa':
        return susun_tabel(['Lensa', 'Pola'] if id_ else ['Lens', 'Pattern'], [[f'{x["kode"]} {x["nama"]}', x['pola'].replace('|', ', ')] for x in rc.get('lensa', [])], nm)
    if nm.startswith('sebaran_'):
        sl = lambda s: re.sub(r'\W+', '_', s.strip().lower()).strip('_')
        kol = next((x for x in (eks[0] if eks else []) if sl(x) == nm[8:]), None)
        if not kol:
            return None
        g = defaultdict(list)
        for b in eks:
            for z in dict.fromkeys(z.strip() for z in (b.get(kol) or '').split(';') if z.strip()):
                g[z[0].upper() + z[1:]].append(b['id'])
        k = [kol[0].upper() + kol[1:].replace('_', ' '), 'Studi' if id_ else 'Studies', 'Rujukan' if id_ else 'References']
        return susun_tabel(k, [[x, len(v), '[' + '; '.join('@' + i for i in v[:6]) + ']' + ((', dan lainnya' if id_ else ', and others') if len(v) > 6 else '')]
                               for x, v in sorted(g.items(), key=lambda x: -len(x[1]))], nm)
    if nm == 'pencarian':
        k = ['Basis data', 'Kueri', 'Tahun', 'Tanggal', 'Rekaman'] if id_ else ['Database', 'Query', 'Years', 'Date', 'Records']
        b = [[x['basis'], x['kueri'], f'{x["dari"]}-{x["sampai"]}', x['tanggal'], x['jumlah']]
             for x in p.data.get('pencarian', []) if 'bola salju' not in x['basis'] or x['berkas'] in str(p.data['sumber'])] or [[x[0], '[TULIS: kueri]', '', '', x[1]] for x in p.data['sumber']]
    elif nm == 'klaster':
        k = ['Klaster', 'Dokumen', 'Tahun median', 'Kata khas', 'Dokumen inti'] if id_ else [
            'Cluster', 'Documents', 'Median year', 'Characteristic keywords', 'Core documents']
        b = [[f'{x["klaster"]}. {x["nama"]}', x['dokumen'], x['tahun_median'], x['kata_khas'].replace(';', ','),
              '[' + '; '.join('@' + i for i in bagi(x['dokumen_inti'])[:3]) + ']']
             for x in baca_csv(p.p('peta', 'klaster.csv'))]
    elif nm == 'sitasi':
        k = ['Dokumen', 'Sitasi', 'Dikutip dalam korpus', 'Sitasi ternormalisasi'] if id_ else ['Document', 'Citations', 'Cited within corpus', 'Normalised citations']
        d = sorted(baca_csv(p.p('peta', 'dokumen.csv')), key=lambda x: -int(x['sitasi'] or 0))[:10]
        b = [[f'[@{x["id"]}]', x['sitasi'], x['dikutip_dalam_korpus'], f'{float(x["sitasi_ternormalisasi"]):.2f}'] for x in d]
    elif nm == 'celah':
        k = ['Topik', 'Topik', 'Bersama', 'Harapan', 'OpenAlex dalam bidang'] if id_ else [
            'Topic', 'Topic', 'Observed', 'Expected', 'OpenAlex within field']
        b = [[x['a'], x['b'], x['bersama'], x['harapan'], '-' if x.get('openalex_konteks') is None else x['openalex_konteks']]
             for x in baca_json(p.p('celah.json')).get('pasangan', [])[:8]]
    elif nm == 'studi':
        qa = {x['kode'] for x in rc.get('mutu', [])}
        kol = [x for x in (eks[0] if eks else []) if x not in MATRIKS and '(kutipan' not in x and x != 'diisi_dari' and x not in qa][:5]
        e = eks
        e = [x for x in e if any(x.get(z) for z in kol)]
        k = ['Studi' if id_ else 'Study'] + [x[0].upper() + x[1:].replace('_', ' ') for x in kol]
        b = [[f'[@{x["id"]}]'] + [x.get(z, '') for z in kol] for x in e]
    else:
        return None
    return susun_tabel(k, b, nm)


def susun_tabel(k, b, nm):
    if not b:
        return f'[TULIS: tabel {nm} belum ada isinya]'
    s = lambda x: str(x).replace('|', '/').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(k) + ' |', '| ' + ' | '.join(['---'] * len(k)) + ' |']
                     + ['| ' + ' | '.join(map(s, r)) + ' |' for r in b])


def rujukan_luar(p):
    f = p.p('rujukan-luar.csv')
    return {r['id']: r for r in baca_csv(os.path.join(sambung.SINI, '..', 'aset', 'rujukan-metode.csv'))
            + (baca_csv(f) if os.path.exists(f) else [])}


def rujuk(p, a):
    d = [impor.rapikan_doi(x) for x in a.doi]
    r = impor.rujukan_doi(d)
    lama = [x for x in rujukan_luar(p).values()]
    impor.beri_id(r, lama + p.korpus(False))
    f = p.p('rujukan-luar.csv')
    ada = {x['id']: x for x in (baca_csv(f) if os.path.exists(f) else [])}
    ada.update({x['id']: x for x in r})
    tulis_csv(f, KOLOM, ada.values())
    p.simpan('rujuk', ', '.join(x['doi'] for x in r))
    for x in r:
        print(f"{x['id']}  {x['penulis'][:50]} ({x['tahun']}). {x['judul']}" + ('  DITARIK' if x['ditarik'] else ''))
        print(f"    {x['abstrak'][:300] or 'tanpa abstrak'}")
    for x in set(d) - {y['doi'] for y in r}:
        print('TIDAK DITEMUKAN:', x)


def draf(p, a):
    if os.path.exists(p.p('draf.md')):
        raise Galat('draf.md sudah ada dan tidak ditimpa. Ubah namanya bila ingin mulai dari kerangka baru.')
    v = nilai_naskah(p)
    s = open(os.path.join(sambung.SINI, '..', 'references', f'kerangka-{a.bahasa}.md'), encoding='utf-8').read()
    m = re.search(r'<!-- klaster -->\n(.*?)<!-- /klaster -->\n', s, re.S)
    s = s.replace(m[0], ''.join(m[1].replace('#c#', str(c)) for c in range(1, p.data['peta']['klaster'] + 1)))
    q = [x['kode'] for x in p.data.get('rancangan', {}).get('pertanyaan', [])] or ['PP1', 'PP2', 'PP3', 'PP4']
    m = re.search(r'<!-- pertanyaan -->\n(.*?)<!-- /pertanyaan -->\n', s, re.S)
    s = s.replace(m[0], ''.join(m[1].replace('#q#', x).replace('#i#', str(i)) for i, x in enumerate(q[1:-1], 3)))
    dan = 'dan' if a.bahasa == 'id' else 'and'
    s = s.replace('#q1#', q[0]).replace('#qn#', q[-1]).replace('#in#', str(max(3, len(q) + 1))).replace(
        '#qs#', f'{", ".join(q[:-1])}, {dan} {q[-1]}' if len(q) > 2 else f' {dan} '.join(q))
    if a.judul:
        s = re.sub(r'^# .*', lambda _: '# ' + a.judul, s, count=1)
    p.data['bahasa_naskah'] = a.bahasa
    if not os.path.exists(p.p('prisma.svg')):
        tulis_teks(p.p('prisma.svg'), gambar.prisma(hitung_prisma(p), a.bahasa))
    alur(p)
    gambar_telaah(p)
    for x, ganti in (('kata', 'jaringan-kata'), ('ko-sitasi', 'ko-sitasi'), ('negara', 'kolaborasi-negara')):
        if not cari_gambar(p, f'vosviewer-{x}'):    # versi R atau Python menggantikannya
            s = re.sub(r', (ditampilkan dengan|displayed with) VOSviewer Online(?=\]\(gambar:vosviewer-' + x + ')', '', s)
            s = s.replace(f'vosviewer-{x}', ganti)
    tak = {g for g in re.findall(r'!\[.*?\]\(gambar:(.+?)\)', s) if not cari_gambar(p, g)}

    def saring_paragraf(m):                    # gambar yang tidak ada dibuang; paragrafnya tinggal menyebut gambar yang tersisa
        g = re.findall(r'\{\{gbr\.([\w-]+)\}\}', m[0])
        if not tak & set(g):
            return m[0]
        sisa = [f'{{{{gbr.{x}}}}}' for x in dict.fromkeys(g) if x not in tak]
        baca = 'baca {}. Apa polanya, dan apa artinya bagi pertanyaan penelitian?' if a.bahasa == 'id' else \
            'read {}. What is the pattern, and what does it mean for the research question?'
        return f'[TULIS: {baca.format(f" {dan} ".join(sisa))}]\n\n' if sisa else ''
    s = re.sub(r'(?m)^.*\{\{gbr\..*\n+', saring_paragraf, s)
    if not p.data.get('rancangan', {}).get('lensa'):
        s = re.sub(r'<!-- lensa -->\n.*?<!-- /lensa -->\n', '', s, flags=re.S)
    s = re.sub(r'<!-- /?lensa -->\n', '', s)
    tulis_teks(p.p('draf.md'), s)
    p.simpan('draf', a.bahasa)
    print(f'{p.p("draf.md")}: kerangka dengan {s.count("[TULIS")} bagian yang perlu ditulis.')
    print('Token yang tersedia:', ', '.join(f'{k}={x}' for k, x in v.items() if x is not None))
    print('Belum tersedia:', ', '.join(k for k, x in v.items() if x is None) or 'tidak ada')


def susun(p, a):
    if not os.path.exists(p.p('draf.md')):
        raise Galat('draf.md belum ada. Jalankan perintah draf lebih dulu.')
    asli, v, bhs = open(p.p('draf.md'), encoding='utf-8').read(), nilai_naskah(p), p.data.get('bahasa_naskah', 'id')
    kor = {r['id']: r for r in p.korpus()}
    luar = rujukan_luar(p)
    semua = {**luar, **kor}
    asli = re.sub(r'<!--(?!p-->).*?-->\n?', '', asli, flags=re.S)
    try:
        nomor = naskah.penomoran(asli, bhs)
    except ValueError as e:
        raise Galat(str(e))
    v.update(nomor)
    asing = {t for t in naskah.TOKEN.findall(asli) if t not in v and not t.startswith('tabel.')}
    if asing:
        raise Galat('Token tidak dikenal di draf.md: ' + ', '.join(sorted(asing)))
    alur(p)
    gambar_telaah(p)
    tulis_teks(p.p('prisma.svg'), gambar.prisma(hitung_prisma(p), bhs))
    hilang = sorted(g for g in set(re.findall(r'\]\(gambar:(.+?)\)', asli)) if not cari_gambar(p, g))
    if hilang:
        raise Galat('Gambar tidak ada: ' + ', '.join(hilang) + '. Jalankan peta atau grafik, atau hapus dari draf.md.')
    s = re.sub(r'\]\(gambar:(.+?)\)', lambda m: f']({cari_gambar(p, m[1])})', asli)
    for t in set(re.findall(r'\{\{\s*tabel\.(\w+)\s*\}\}', s)):
        b = tabel_naskah(p, t, bhs, None)
        if b is None:
            raise Galat(f'Tabel tidak dikenal: {t}')
        if bhs == 'id' and t not in ('kueri', 'pencarian', 'pola_lensa'):
            b = re.sub(r'(?<=\| )[^|\n]+(?= \|)', lambda m: naskah.desimal(m[0]), b)
        s = re.sub(r'\{\{\s*tabel\.' + t + r'\s*\}\}', lambda _: b, s)
    s, kosong = naskah.isi_token(s, v, bhs)
    ids = [i.strip()[1:] for g in naskah.SITASI.findall(s) for i in g.split(';')]
    rusak = [x for x in re.findall(r'\[@[^\]]*\]', s) if not naskah.SITASI.fullmatch(x)]
    tak = sorted({i for i in ids if i not in semua})
    if tak or rusak:
        raise Galat('Sitasi tidak ada di korpus atau rujukan-luar.csv: ' + ', '.join(tak + rusak)
                    + '. Tidak ada naskah yang dibuat.')
    tarik = sorted({i for i in ids if semua[i]['ditarik']})
    pakai = {i: semua[i] for i in ids}
    th = naskah.tanda_tahun(pakai.values())
    dan = '&'
    s = re.sub(r'(?<=\| )\[@(A[0-9a-f]{6})\](?= \|)', lambda m: f'{naskah.sebut(semua[m[1]], dan)} ({th[m[1]]})', s)
    s = naskah.SITASI.sub(lambda m: '(' + '; '.join(
        f'{naskah.sebut(semua[i], dan)}, {th[i]}' for i in sorted(
            (x.strip()[1:] for x in m[1].split(';')), key=lambda i: (naskah.sebut(semua[i], dan).lower(), th[i]))) + ')', s)
    cap = cap_ai(p)
    if cap:
        en = f'PRELIMINARY: {v["n_diputuskan_ai"]} of {v["n_disaring"]} screening decisions were made by AI and not yet checked by a person.'
        s = re.sub(r'^(# .*\n)', lambda m: m[1] + '\n> ' + (cap + '.' if bhs == 'id' else en) + '\n', s, count=1)
    dp = sorted((naskah.pustaka(r, th[i]) for i, r in pakai.items()), key=str.lower)
    s = s.rstrip() + '\n\n## ' + ('Daftar Pustaka' if bhs == 'id' else 'References') + '\n\n' + ''.join(
        f'<!--p-->\n{x}\n\n' for x in dp)
    gagal = naskah.docx(s, p.p('naskah.docx'), p.f)
    tulis_teks(p.p('naskah.md'), s.replace('<!--p-->\n', ''))
    tulis_teks(p.p('pustaka.bib'), '\n'.join(naskah.bibtex(r) for r in pakai.values()))
    eks = {b['id']: b for b in xlsx_mini.baca(p.p('ekstraksi.xlsx'))} if os.path.exists(p.p('ekstraksi.xlsx')) else {}
    angka = naskah.periksa_angka(asli, semua, eks, {str(t) for t in range(v['tahun_awal'], v['tahun_akhir'] + 1)})
    masuk = {b['id'] for b in p.saringan(False) if putusan(b) == 'I'}
    p.simpan('susun', f'{len(pakai)} rujukan, {len(angka)} angka perlu diperiksa')
    print(f'{p.p("naskah.docx")}: {len(pakai)} rujukan ({sum(i in kor for i in pakai)} dari korpus), '
          f'{s.count("[TULIS")} bagian belum ditulis')
    if cap:
        print(cap)
    if kosong:
        print('ANGKA BELUM ADA:', ', '.join(kosong))
    if tarik:
        print('DITARIK, jangan disitasi sebagai bukti:', ', '.join(tarik))
    ulas = {impor.rapikan_doi(x['doi']) for x in p.data.get('rancangan', {}).get('tinjauan', [])}       # memang bukan studi yang ditelaah
    keluar = sorted(i for i in pakai if i in kor and i not in masuk and kor[i]['doi'] not in ulas) if masuk else []
    if keluar:
        print('PERIKSA: disitasi padahal tidak lolos penyaringan:', ', '.join(keluar))
    for x, k in angka[:40]:
        print(f'PERIKSA ANGKA {x}: "{k}"')
    for x in naskah.periksa_koherensi(asli, p.data.get('rancangan', {}), bhs):
        print('KOHERENSI:', x)
    if gagal:
        print('Gambar perlu disisipkan manual (tidak ada pengubah SVG):', ', '.join(gagal))


def main():
    u = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    u.add_argument('--proyek', default='proyek-slr', help='folder kerja (bawaan: proyek-slr)')
    s = u.add_subparsers(dest='perintah', required=True)
    th = datetime.date.today().year

    def sub(nm, f, bantu):
        x = s.add_parser(nm, help=bantu)
        x.set_defaults(f=f)
        return x
    x = sub('rancang', rancang, 'membaca rancangan.json: PICOC, pertanyaan, kriteria, mutu')
    x.add_argument('berkas')
    x = sub('cari', cari, 'mencari di OpenAlex (judul dan abstrak)')
    x.add_argument('kueri', nargs='?', help='bawaan: kueri dari rancangan; boleh memakai AND, OR, NOT, tanda kurung, dan "frasa"')
    x.add_argument('--dari', type=int)
    x.add_argument('--sampai', type=int)
    x.add_argument('--maks', type=int, default=2000)
    x = sub('gabung', gabung, 'menggabung ekspor basis data dan membuang duplikat')
    x.add_argument('berkas', nargs='+', help='.csv .txt .ris .bib .nbib; sebutkan semuanya setiap kali')
    x.add_argument('--duplikat', help='id yang dipastikan duplikat, dipisah koma')
    x.add_argument('--tahun', help='misalnya 2018-2026')
    x.add_argument('--bahasa', help='misalnya en,id')
    x.add_argument('--tanpa-jenis', help='jenis dokumen yang dikeluarkan, misalnya "editorial,erratum"')
    x = sub('bola-salju', bola_salju, 'satu putaran: rujukan dan pengutip dari dokumen yang lolos')
    x.add_argument('--min', type=int, default=2, help='rujukan diambil bila dikutip paling sedikit sekian dokumen')
    sub('lengkapi', lengkapi, 'mengambil referensi versi OpenAlex lewat DOI')
    x = sub('gold', gold, 'mengukur recall terhadap artikel yang wajib tertangkap')
    x.add_argument('berkas', help='satu DOI atau judul per baris')
    sub('saring', saring, 'membuat atau memperbarui saringan.xlsx')
    x = sub('usulan', usulan, 'memasukkan usulan AI: CSV id,usulan,dasar')
    x.add_argument('berkas')
    sub('cek-saring', cek_saring, 'jumlah keputusan, konflik, dan kappa')
    x = sub('peta', peta, 'analisis bibliometrik')
    x.add_argument('--semua', action='store_true', help='abaikan hasil penyaringan')
    x.add_argument('--resolusi', type=float, default=1.0)
    x.add_argument('--min-klaster', type=int, help='bawaan: 10%% dari dokumen, paling sedikit 3')
    x.add_argument('--min-kata', type=int, help='kemunculan minimal kata kunci')
    x.add_argument('--tesaurus', help='format VOSviewer: label<TAB>replace by')
    x.add_argument('--bahasa-gambar', choices=('id', 'en'), default='id')
    x = sub('nama', beri_nama, 'menamai klaster: nama "1=Nama klaster" "2=..."')
    x.add_argument('nama', nargs='+')
    x = sub('pilih', pilih, 'memilih dokumen untuk teks penuh dari tiap klaster')
    x.add_argument('--jumlah', type=int, help='bawaan: semua')
    x.add_argument('--urut', choices=('cbis', 'nc'), default='cbis')
    x.add_argument('--tambah', help='id yang ditambahkan manual, dipisah koma')
    x = sub('matriks', matriks, 'membuat atau memperbarui ekstraksi.xlsx')
    x.add_argument('--kolom', help='dipisah koma')
    x = sub('prisma', prisma, 'diagram alur dan pemeriksaan jumlah')
    x.add_argument('--bahasa-gambar', choices=('id', 'en'))
    x = sub('laporan', laporan, 'laporan.html')
    x.add_argument('--judul', default='Tinjauan literatur sistematis dan bibliometrik')
    x = sub('celah', celah, 'mencari kandidat celah riset beserta buktinya')
    x.add_argument('--konteks', help='istilah bidang untuk hitung ulang di OpenAlex; bawaan: kueri pencarian')
    x.add_argument('--silang', action='append', help='dua kolom ekstraksi, misalnya "metode,populasi"; boleh diulang')
    x.add_argument('--cek', action='append', help='kueri tambahan untuk menguji satu celah; hasilnya jadi token cek1, cek2')
    x.add_argument('--tanpa-cek', action='store_true', help='jangan menghitung ulang di OpenAlex')
    x = sub('grafik', grafik_r, 'menjalankan bibliometrix di R: 30 lebih gambar dan galeri.html')
    x.add_argument('--rscript', help='letak Rscript bila tidak ada di PATH')
    sub('lensa', lensa, 'menghitung tema dan irisannya lewat pola kata di rancangan')
    x = sub('uji-buta', uji_buta, 'sampel acak tanpa usulan AI untuk menguji penyaringan; jalankan lagi setelah diisi')
    x.add_argument('--persen', type=float, default=15)
    x = sub('teks', teks, 'daftar teks penuh akses terbuka untuk artikel terpilih; --unduh mengambilnya dari PubMed Central dan penerbit')
    x.add_argument('--unduh', action='store_true')
    x = sub('nilai-teks', nilai_teks, 'penilaian teks penuh oleh AI: CSV id,putusan,kode,dasar')
    x.add_argument('berkas')
    x = sub('isi', isi, 'mengisi ekstraksi dari CSV id,kolom,nilai,kutipan,asal (asal: abstrak atau teks)')
    x.add_argument('berkas')
    x = sub('rujuk', rujuk, 'menambah rujukan di luar korpus lewat DOI, untuk pendahuluan dan metode')
    x.add_argument('doi', nargs='+')
    x = sub('draf', draf, 'membuat kerangka draf.md dengan token angka')
    x.add_argument('--bahasa', choices=('id', 'en'), default='id')
    x.add_argument('--judul', default='')
    x = sub('susun', susun, 'mengisi angka dan sitasi, memeriksa koherensi, lalu membuat naskah.docx')
    x = sub('mode', mode, 'ai: usulan AI dipakai sementara; orang: hanya keputusan orang')
    x.add_argument('pilihan', choices=('ai', 'orang'))
    sub('status', status, 'tahap sekarang dan langkah berikutnya')
    a = u.parse_args()
    if a.perintah == 'nama' and any('=' not in x for x in a.nama):
        u.error('tulis nama sebagai nomor=nama, misalnya "1=Nama klaster"')
    try:
        a.f(Proyek(a.proyek), a)
    except (Galat, impor.LayananGagal, FileNotFoundError, PermissionError) as e:
        print('GAGAL:', e, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

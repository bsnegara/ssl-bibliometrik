"""Gambar SVG untuk naskah dan laporan. Satu warna untuk satu seri; identitas klaster memakai letak dan label."""
import math
from html import escape

TINTA, REDUP, GARIS, BIRU = '#191919', '#666666', '#dddddd', '#257de0'
T = {
    'id': {'produksi': 'Publikasi per tahun', 'sumber': 'Sumber dengan publikasi terbanyak',
           'negara': 'Negara asal penulis (dokumen)', 'tematik': 'Peta tematik kata kunci',
           'kunci': 'Kelompok kata kunci', 'dok': 'dokumen', 'sentral': 'Sentralitas (keterkaitan antartema)',
           'padat': 'Kepadatan (perkembangan tema)', 'motor': 'Tema motor', 'khusus': 'Tema khusus',
           'dasar': 'Tema dasar', 'muncul': 'Tema muncul atau meredup', 'waktu': 'Klaster dokumen menurut tahun',
           'klaster': 'Klaster', 'tanpa': 'Tanpa klaster',
           'p_id': 'Rekaman dari basis data', 'p_dup': 'Dikeluarkan sebelum penyaringan', 'p_duplikat': 'Duplikat',
           'p_saring': 'Judul dan abstrak disaring', 'p_buang': 'Dikeluarkan', 'p_peta': 'Dipetakan secara bibliometrik',
           'p_sampel': 'Tidak dipilih untuk telaah mendalam', 'p_cari': 'Teks penuh dicari',
           'p_td': 'Teks penuh tidak diperoleh', 'p_nilai': 'Teks penuh dinilai', 'p_masuk': 'Studi disintesis',
           'tahap': ('Identifikasi', 'Penyaringan', 'Bibliometrik', 'Kelayakan', 'Tercakup'),
           'draf': 'DRAF: penyaringan belum selesai'},
    'en': {'produksi': 'Publications per year', 'sumber': 'Most productive sources',
           'negara': 'Countries of author affiliations (documents)', 'tematik': 'Thematic map of keywords',
           'kunci': 'Keyword clusters', 'dok': 'documents', 'sentral': 'Centrality (relevance degree)',
           'padat': 'Density (development degree)', 'motor': 'Motor themes', 'khusus': 'Niche themes',
           'dasar': 'Basic themes', 'muncul': 'Emerging or declining themes', 'waktu': 'Document clusters by year',
           'klaster': 'Cluster', 'tanpa': 'Unclustered',
           'p_id': 'Records identified from databases', 'p_dup': 'Removed before screening', 'p_duplikat': 'Duplicates',
           'p_saring': 'Titles and abstracts screened', 'p_buang': 'Excluded', 'p_peta': 'Bibliometrically mapped',
           'p_sampel': 'Not selected for in-depth review', 'p_cari': 'Reports sought for retrieval',
           'p_td': 'Reports not retrieved', 'p_nilai': 'Reports assessed for eligibility',
           'p_masuk': 'Studies synthesised',
           'tahap': ('Identification', 'Screening', 'Bibliometric', 'Eligibility', 'Included'),
           'draf': 'DRAFT: screening incomplete'}}


def potong(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


def bungkus(s, n, baris=9):
    hasil, b = [], ''
    for k in s.split():
        if b and len(b) + len(k) + 1 > n:
            hasil.append(b)
            b = k
        else:
            b = f'{b} {k}'.strip()
    hasil.append(b)
    if len(hasil) > baris:
        hasil = hasil[:baris]
        hasil[-1] = potong(hasil[-1] + ' ………', n)
    return hasil


def teks(x, y, s, uk=12, w=TINTA, jangkar='start', tebal=False, lain=''):
    if tebal:
        lain += ' font-weight="600"'
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{uk}" fill="{w}" text-anchor="{jangkar}"{lain}>'
            f'{escape(str(s))}</text>')


def berhalo(x, y, s, uk):
    """Label dengan tepi putih. Dua lapis, karena Word dan sebagian pembaca SVG mengabaikan paint-order."""
    return (teks(x, y, s, uk, '#fff', 'middle', lain=' stroke="#fff" stroke-width="3" stroke-linejoin="round"')
            + teks(x, y, s, uk, TINTA, 'middle'))


def svg(l, t, isi, judul):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {l:.0f} {t:.0f}" width="{l:.0f}" height="{t:.0f}" '
            f'font-family="Arial, Helvetica, sans-serif" role="img" aria-label="{escape(judul)}">'
            f'<rect width="100%" height="100%" fill="#ffffff"/>{teks(16, 26, judul, 15, tebal=True)}{"".join(isi)}</svg>')


def langkah(maks):
    if maks <= 5:
        return 1
    p = 10 ** math.floor(math.log10(maks / 4))
    return next(int(m * p) for m in (1, 2, 5, 10) if m * p * 5 >= maks)


def kolom_tahun(data, bhs):
    """data: [(tahun, jumlah)] tanpa tahun yang terlewat"""
    t = T[bhs]
    L, A, kiri, atas = 720, 300, 46, 48
    maks = max(n for _, n in data)
    s = langkah(maks)
    puncak = math.ceil(maks / s) * s
    y = lambda v: atas + A - 90 - (A - 90) * v / puncak + 0
    isi = []
    for v in range(0, puncak + 1, s):
        isi.append(f'<line x1="{kiri}" x2="{L - 16}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{GARIS}"/>')
        isi.append(teks(kiri - 8, y(v) + 4, v, 11, REDUP, 'end'))
    slot = (L - 16 - kiri) / len(data)
    lb = min(34, slot - 3)
    tiap = max(1, math.ceil(len(data) / 16))
    for i, (th, n) in enumerate(data):
        x = kiri + slot * i + (slot - lb) / 2
        if n:
            h, r = y(0) - y(n), min(4, lb / 2, y(0) - y(n))
            isi.append(f'<path d="M{x:.1f} {y(0):.1f}v{-(h - r):.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{lb - 2 * r:.1f}'
                       f'q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z" fill="{BIRU}"><title>{th}: {n}</title></path>')
            if len(data) <= 16:
                isi.append(teks(x + lb / 2, y(n) - 6, n, 11, TINTA, 'middle'))
        if i % tiap == 0:
            isi.append(teks(x + lb / 2, y(0) + 18, th, 11, REDUP, 'middle'))
    return svg(L, y(0) + 34, isi, t['produksi'])


def batang(data, judul):
    """data: [(label, jumlah)]"""
    L, kiri, atas, tg = 720, 320, 44, 26
    maks = max(n for _, n in data)
    isi = []
    for i, (lab, n) in enumerate(data):
        y, p = atas + i * tg, max(2, (L - kiri - 60) * n / maks)
        r = min(4, p)
        isi.append(teks(kiri - 10, y + 13, potong(lab, 48), 12, TINTA, 'end', lain=''))
        isi.append(f'<path d="M{kiri} {y}h{p - r:.1f}q{r} 0 {r} {r}v{18 - 2 * r}q0 {r} {-r} {r}h{-(p - r):.1f}z" '
                   f'fill="{BIRU}"><title>{escape(lab)}: {n}</title></path>')
        isi.append(teks(kiri + p + 6, y + 13, n, 12, TINTA))
    return svg(L, atas + len(data) * tg + 12, isi, judul)


def kelompok_kata(kel, sisi, bhs):
    """kel: [(nama, [(kata, frekuensi)])]; sisi: {(kata, kata): jumlah}. Tiap klaster satu petak."""
    t = T[bhs]
    per, lp, tp, atas = (2 if len(kel) > 1 else 1), 400, 290, 44
    maks = max(f for _, k in kel for _, f in k)
    isi = []
    for n, (nm, kata) in enumerate(kel):
        x0, y0 = 12 + (n % per) * (lp + 12), atas + (n // per) * (tp + 12)
        isi.append(f'<rect x="{x0}" y="{y0}" width="{lp}" height="{tp}" rx="6" fill="#fff" stroke="{GARIS}"/>')
        isi.append(teks(x0 + 12, y0 + 20, potong(f'{n + 1}. {nm}', 52), 12, tebal=True))
        kata = kata[:9]
        cx, cy, pos = x0 + lp / 2, y0 + tp / 2 + 12, {}
        for i, (k, f) in enumerate(kata):
            s = 2 * math.pi * (i - 1) / max(1, len(kata) - 1) - math.pi / 2
            pos[k] = (cx, cy) if i == 0 else (cx + 135 * math.cos(s), cy + 92 * math.sin(s))
        kuat = max([v for (a, b), v in sisi.items() if a in pos and b in pos] or [1])
        for (a, b), v in sisi.items():
            if a in pos and b in pos:
                isi.append(f'<line x1="{pos[a][0]:.1f}" y1="{pos[a][1]:.1f}" x2="{pos[b][0]:.1f}" y2="{pos[b][1]:.1f}" '
                           f'stroke="#b9c4d0" stroke-width="{0.6 + 3 * v / kuat:.1f}"/>')
        for k, f in kata:
            x, y = pos[k]
            r = 4 + 12 * math.sqrt(f / maks)
            isi.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{BIRU}" stroke="#fff" stroke-width="2">'
                       f'<title>{escape(k)}: {f}</title></circle>')
        for k, f in kata:                       # label di atas semua garis
            x, y = pos[k]
            r = 4 + 12 * math.sqrt(f / maks)
            isi.append(berhalo(x, y + r + 12, potong(k, 24), 11))
    brs = math.ceil(len(kel) / per)
    return svg(24 + per * (lp + 12) - 12, atas + brs * (tp + 12), isi, t['kunci'])


def tematik(tema, bhs):
    """tema: [(nama, sentralitas, kepadatan, jumlah)]. Letak memakai peringkat, garis bagi di median."""
    t = T[bhs]
    L, A, k0, a0 = 720, 560, 50, 50
    lb, tg = L - k0 - 20, A - a0 - 50
    n = len(tema)
    pr = lambda i: {x[0]: j for j, x in enumerate(sorted(tema, key=lambda z: (z[i], z[0])))}
    px, py = pr(1), pr(2)
    isi = [f'<rect x="{k0}" y="{a0}" width="{lb}" height="{tg}" fill="none" stroke="{GARIS}"/>',
           f'<line x1="{k0 + lb / 2}" x2="{k0 + lb / 2}" y1="{a0}" y2="{a0 + tg}" stroke="#aaa" stroke-dasharray="4 4"/>',
           f'<line x1="{k0}" x2="{k0 + lb}" y1="{a0 + tg / 2}" y2="{a0 + tg / 2}" stroke="#aaa" stroke-dasharray="4 4"/>',
           teks(k0 + 8, a0 + 18, t['khusus'], 12, REDUP), teks(k0 + lb - 8, a0 + 18, t['motor'], 12, REDUP, 'end'),
           teks(k0 + 8, a0 + tg - 8, t['muncul'], 12, REDUP),
           teks(k0 + lb - 8, a0 + tg - 8, t['dasar'], 12, REDUP, 'end'),
           teks(k0 + lb / 2, a0 + tg + 28, t['sentral'] + ' →', 12, REDUP, 'middle'),
           teks(0, 0, t['padat'] + ' →', 12, REDUP, 'middle',
                lain=f' transform="translate({k0 - 18} {a0 + tg / 2}) rotate(-90)"')]
    maks = max(x[3] for x in tema)
    lab = []
    for nm, _, _, f in sorted(tema, key=lambda x: -x[3]):
        x = k0 + 90 + (lb - 180) * ((px[nm] + 0.5) / n)
        y = a0 + tg - 50 - (tg - 100) * ((py[nm] + 0.5) / n)
        r = 7 + 21 * math.sqrt(f / maks)
        isi.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{BIRU}" fill-opacity=".75" stroke="#fff" '
                   f'stroke-width="2"><title>{escape(nm)}: {f}</title></circle>')
        lab.append(berhalo(x, y + r + 13, potong(nm, 34), 12))
    return svg(L, A, isi + lab, t['tematik'])


def petak_waktu(baris, tahun, bhs):
    """baris: [(nama klaster, {tahun: jumlah})]"""
    t = T[bhs]
    kiri, atas, tg = 300, 64, 32
    lb = min(56, 400 / len(tahun)) if len(tahun) > 7 else 56
    maks = max(max(d.values() or [0]) for _, d in baris) or 1
    isi = []
    tiap = max(1, math.ceil(30 / lb))
    for i, th in enumerate(tahun):
        if i % tiap == 0:
            isi.append(teks(kiri + lb * (i + .5), atas - 8, th, 11, REDUP, 'middle'))
    for r, (nm, d) in enumerate(baris):
        y = atas + r * tg
        isi.append(teks(kiri - 10, y + tg / 2 + 4, potong(nm, 44), 12, TINTA, 'end'))
        for i, th in enumerate(tahun):
            v = d.get(th, 0)
            a = v / maks
            c = '#%02x%02x%02x' % tuple(round(p + (q - p) * a) for p, q in zip((240, 246, 253), (20, 78, 150)))
            isi.append(f'<rect x="{kiri + lb * i + 1:.1f}" y="{y + 1}" width="{lb - 2:.1f}" height="{tg - 2}" rx="3" '
                       f'fill="{c if v else "#f6f6f6"}"><title>{escape(nm)}, {th}: {v}</title></rect>')
            if v and lb >= 20:
                isi.append(teks(kiri + lb * (i + .5), y + tg / 2 + 4, v, 11, '#fff' if a > .45 else TINTA, 'middle'))
    return svg(max(kiri + lb * len(tahun) + 16, 480), atas + len(baris) * tg + 14, isi, t['waktu'])


def prisma(p, bhs):
    """Diagram alur mengikuti urutan PRISMA 2020, dengan tambahan kotak pemetaan bibliometrik."""
    t = T[bhs]
    n = lambda v: f'(n = {v})' if v is not None else '(n = …)'
    tahap = t['tahap']
    utama = [(tahap[0], [t['p_id'] + ' ' + n(p['total'])] + [f'{a} {n(j)}' for a, j in p['sumber']],
              [t['p_dup'] + ':', f"{t['p_duplikat']} {n(p['duplikat'])}"] + [f'{a} {n(j)}' for a, j in p['sebelum']]),
             (tahap[1], [t['p_saring'], n(p['disaring'])],
              [f"{t['p_buang']} {n(p['buang_judul'])}"] + [f'{a} {n(j)}' for a, j in p['alasan_judul']]),
             (tahap[2], [t['p_peta'], n(p['dipetakan'])],
              [f"{t['p_sampel']} {n(p['tak_sampel'])}"] if p['tak_sampel'] else None),
             (tahap[3], [t['p_cari'], n(p['dicari'])], [f"{t['p_td']} {n(p['tak_dapat'])}"]),
             ('', [t['p_nilai'], n(p['dinilai'])],
              [f"{t['p_buang']} {n(p['buang_penuh'])}"] + [f'{a} {n(j)}' for a, j in p['alasan_penuh']]),
             (tahap[4], [t['p_masuk'], n(p['masuk'])], None)]
    isi, y, xk, lk, xs, ls = [], 58, 16, 320, 390, 314
    if p['draf']:
        isi.append(teks(704, 26, {'id': 'DRAF: ada keputusan AI yang belum diperiksa orang', 'en': 'DRAFT: includes AI decisions not yet checked'}[bhs]
                        if p.get('cap') else t['draf'], 12, '#a32020', 'end', tebal=True))

    def kotak(x, yk, l, brs, tk):
        isi.append(f'<rect x="{x}" y="{yk}" width="{l}" height="{tk}" rx="4" fill="#fff" stroke="#555"/>')
        for i, b in enumerate(brs):
            isi.append(teks(x + 12, yk + 20 + 16 * i, b, 12))
    panah = lambda x1, y1, x2, y2: (
        f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#555" fill="none"/>' +
        (f'<path d="M{x2 - 4} {y2 - 7}h8l-4 7z" fill="#555"/>' if x1 == x2 else
         f'<path d="M{x2 - 7} {y2 - 4}v8l7 -4z" fill="#555"/>'))
    for i, (nm, kiri, kanan) in enumerate(utama):
        a = [z for b in kiri for z in bungkus(b, 48)]
        b = [z for q in kanan or [] for z in bungkus(q, 46)]
        ta, tb = 16 * len(a) + 14, 16 * len(b) + 14 if b else 0
        tk = max(ta, tb)
        kotak(xk, y, lk, a, tk)
        if b:
            kotak(xs, y, ls, b, tb)
            isi.append(panah(xk + lk, y + min(tk, tb) / 2, xs, y + min(tk, tb) / 2))
        if nm:
            isi.append(teks(xk, y - 7, nm, 11, REDUP, tebal=True))
        if i < len(utama) - 1:
            isi.append(panah(xk + lk / 2, y + tk, xk + lk / 2, y + tk + 30))
        y += tk + 30
    return svg(720, y - 14, isi, 'PRISMA 2020')

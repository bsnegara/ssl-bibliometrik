"""Grafik bibliometrik tanpa R (SVG). Nama gambarnya sama dengan keluaran aset/analisis.R, jadi naskah bisa memakai salah satunya."""
import math, random
from collections import Counter
from html import escape

import jaringan
from gambar import BIRU, GARIS, REDUP, TINTA, batang, berhalo, kolom_tahun, potong, svg, teks

WARNA = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
ABU = '#b9b9b9'


def _angka(v):
    return f'{v:g}' if v < 10 or v == int(v) else f'{v:.0f}'


def _tangga(maks):
    p = 10 ** math.floor(math.log10(maks / 4)) if maks > 0 else 1
    return next(m * p for m in (1, 2, 2.5, 5, 10) if m * p * 5 >= maks)


def garis(seri, judul, sumbu_y, sumbu_x='', persen=False, putus=(), kanan=190):
    """seri: [(nama, [(x, y)])] dengan nilai x yang sama untuk semua seri"""
    L, T, kiri, atas, bwh = 720, 370, 62, 64, 52
    if len(seri) == 1 and not seri[0][0]:
        kanan = 24
    xs = sorted({x for _, d in seri for x, _ in d})
    maks = max(y for _, d in seri for _, y in d) or 1
    s = _tangga(maks)
    puncak = math.ceil(maks / s - 1e-9) * s
    X = lambda v: kiri + (L - kanan - kiri) * (v - xs[0]) / ((xs[-1] - xs[0]) or 1)
    Y = lambda v: T - bwh - (T - bwh - atas) * v / puncak
    isi, v = [], 0
    while v <= puncak + 1e-9:
        isi.append(f'<line x1="{kiri}" x2="{L - kanan}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GARIS}"/>')
        isi.append(teks(kiri - 8, Y(v) + 4, f'{100 * v:.0f}%' if persen else _angka(v), 11, REDUP, 'end'))
        v += s
    for x in xs[::max(1, math.ceil(len(xs) / 14))]:
        isi.append(teks(X(x), T - bwh + 18, x, 11, REDUP, 'middle'))
    ujung = []
    for i, (nm, d) in enumerate(seri):
        w = REDUP if i in putus else WARNA[i % 8]
        isi.append(f'<polyline fill="none" stroke="{w}" stroke-width="2"{" stroke-dasharray=%s6 5%s" % (chr(34), chr(34)) if i in putus else ""} '
                   f'points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in d)}"/>')
        isi += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4" fill="{w}"><title>{escape(nm)} {x}: {y:g}</title></circle>' for x, y in d]
        if nm:
            ujung.append([Y(d[-1][1]), X(d[-1][0]), nm, w])
        else:
            isi += [teks(X(x), Y(y) - 10, f'{y:.1f}' if y != int(y) else int(y), 11, TINTA, 'middle') for x, y in d]
    ujung.sort()
    for i in range(1, len(ujung)):
        ujung[i][0] = max(ujung[i][0], ujung[i - 1][0] + 15)
    lebih = max(0, ujung[-1][0] - (T - bwh)) if ujung else 0
    for i in range(len(ujung) - 1, -1, -1):
        ujung[i][0] = min(ujung[i][0], T - bwh - 15 * (len(ujung) - 1 - i)) if lebih else ujung[i][0]
        y, x, nm, w = ujung[i]
        isi.append(f'<circle cx="{L - kanan + 14}" cy="{y:.1f}" r="4" fill="{w}"/>' + teks(L - kanan + 23, y + 4, potong(nm, 27), 11.5))
    isi.append(teks(16, 44, sumbu_y, 11, REDUP))
    if sumbu_x:
        isi.append(teks((kiri + L - kanan) / 2, T - 10, sumbu_x, 11, REDUP, 'middle'))
    return svg(L, T, isi, judul)


def bertumpuk(data, nama, judul):
    """data: [(label, a, b)]"""
    L, kiri, atas, tg = 720, 200, 68, 26
    maks = max(a + b for _, a, b in data)
    k = (L - kiri - 60) / maks
    isi = [f'<rect x="{kiri + 190 * i}" y="40" width="12" height="12" rx="2" fill="{WARNA[i]}"/>' + teks(kiri + 18 + 190 * i, 50, n, 12)
           for i, n in enumerate(nama)]
    for i, (lab, a, b) in enumerate(data):
        y = atas + i * tg
        isi.append(teks(kiri - 10, y + 13, potong(lab, 28), 12, TINTA, 'end'))
        if a:
            isi.append(f'<rect x="{kiri}" y="{y}" width="{max(1, a * k - 2):.1f}" height="18" fill="{WARNA[0]}"/>')
        if b:
            isi.append(f'<rect x="{kiri + a * k:.1f}" y="{y}" width="{max(1, b * k):.1f}" height="18" fill="{WARNA[1]}"/>')
        isi.append(teks(kiri + (a + b) * k + 6, y + 13, a + b, 12))
    return svg(L, atas + len(data) * tg + 12, isi, judul)


def mutu(data, judul, nama):
    """data: [(kode, butir, ya, sebagian, tidak)]; satu warna dari pekat ke pucat karena nilainya berurutan"""
    L, kiri, atas, tg, w = 720, 300, 72, 46, ['#1b5fae', '#9cc6f5', '#e4e4e4']
    n = max(sum(x[2:]) for x in data)
    isi = [f'<rect x="{kiri + 130 * i}" y="40" width="12" height="12" rx="2" fill="{w[i]}"/>' + teks(kiri + 18 + 130 * i, 50, s, 12)
           for i, s in enumerate(nama)]
    for i, (kd, butir, *v) in enumerate(data):
        y, x = atas + i * tg, kiri
        isi.append(teks(20, y + 17, kd, 12, TINTA))
        kata, brs = butir.split(), ['']
        for k in kata:
            if len(brs[-1]) + len(k) > 34:
                brs.append('')
            brs[-1] = (brs[-1] + ' ' + k).strip()
        if len(brs) > 2:
            brs = [brs[0], potong(' '.join(brs[1:]), 34)]
        isi += [teks(62, y + (17 if len(brs) == 1 else 10 + 14 * j), b, 11.5, REDUP) for j, b in enumerate(brs)]
        for j, m in enumerate(v):
            if m:
                p = (L - kiri - 30) * m / n
                isi.append(f'<rect x="{x:.1f}" y="{y}" width="{max(1, p - 2):.1f}" height="26" fill="{w[j]}"><title>{escape(kd)} {escape(nama[j])}: {m}</title></rect>')
                isi.append(teks(x + p / 2, y + 17, m, 11.5, '#ffffff' if j == 0 else TINTA, 'middle'))
                x += p
    return svg(L, atas + len(data) * tg + 12, isi, judul)


def rentang(data, judul, sumbu):
    """data: [(label, rendah, tinggi)] dalam persen; titik bila hanya satu nilai"""
    L, kiri, atas, tg, kanan = 720, 190, 58, 21, 74
    lo = max(0, math.floor((min(x[1] for x in data) - 2) / 10) * 10)
    X = lambda v: kiri + (L - kiri - kanan) * (v - lo) / (100 - lo)
    T = atas + len(data) * tg + 34
    isi = []
    for v in range(int(lo), 101, 10):
        isi.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{atas - 8}" y2="{T - 32}" stroke="{GARIS}"/>' + teks(X(v), T - 16, f'{v}%', 11, REDUP, 'middle'))
    for i, (lab, a, b) in enumerate(sorted(data, key=lambda x: (-x[1], -x[2]))):
        y = atas + i * tg + 6
        isi.append(teks(kiri - 12, y + 4, potong(lab, 27), 11.5, TINTA, 'end'))
        if b > a:
            isi.append(f'<line x1="{X(a):.1f}" x2="{X(b):.1f}" y1="{y}" y2="{y}" stroke="{BIRU}" stroke-width="4" stroke-linecap="round" opacity=".45"/>')
        isi += [f'<circle cx="{X(v):.1f}" cy="{y}" r="4.5" fill="{BIRU}"/>' for v in sorted({a, b})]
        isi.append(teks(L - kanan + 14, y + 4, f'{a:g}' if a == b else f'{a:g}–{b:g}', 11, REDUP))
    isi.append(teks(kiri, 42, sumbu, 11, REDUP))
    return svg(L, T, isi, judul)


def tren(data, judul, ket):
    """data: [(kata, jumlah, kuartil1, median, kuartil3)]"""
    L, kiri, atas, tg = 720, 250, 50, 24
    lo, hi = min(d[2] for d in data), max(d[4] for d in data)
    X = lambda v: kiri + 20 + (L - kiri - 60) * (v - lo) / ((hi - lo) or 1)
    maks, b = max(d[1] for d in data), atas + tg * len(data)
    isi = []
    for t in range(lo, hi + 1, max(1, math.ceil((hi - lo + 1) / 12))):
        isi.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{atas - 6}" y2="{b}" stroke="{GARIS}"/>' + teks(X(t), b + 16, t, 11, REDUP, 'middle'))
    for i, (k, n, a, m, c) in enumerate(data):
        y = atas + i * tg + 10
        isi.append(teks(kiri - 6, y + 4, potong(k, 36), 12, TINTA, 'end'))
        isi.append(f'<line x1="{X(a):.1f}" x2="{X(c):.1f}" y1="{y}" y2="{y}" stroke="#9dc8f7" stroke-width="4" stroke-linecap="round"/>')
        isi.append(f'<circle cx="{X(m):.1f}" cy="{y}" r="{3 + 7 * math.sqrt(n / maks):.1f}" fill="{BIRU}"><title>{escape(k)}: {n}</title></circle>')
    isi.append(teks(16, b + 38, ket, 11, REDUP))
    return svg(L, b + 50, isi, judul)


def alir(lapis, sisi, judul):
    """lapis: [(nama lapis, [simpul])]; sisi[i]: {(a, b): bobot} dari lapis i ke i + 1"""
    L, T, atas = 760, 470, 66
    n = len(lapis)
    xs = [150 + (L - 330) * i / (n - 1) for i in range(n)]
    pos, isi, H = [], [], T - atas - 20
    for i, (nm, _) in enumerate(lapis):
        keluar, masuk = Counter(), Counter()
        for (a, _), v in (sisi[i].items() if i < n - 1 else ()):
            keluar[a] += v
        for (_, b), v in (sisi[i - 1].items() if i else ()):
            masuk[b] += v
        nilai = {k: max(keluar[k], masuk[k]) for k in {**keluar, **masuk}}
        urut = sorted(nilai, key=lambda k: (-nilai[k], k))
        skala = (H - 8 * (len(urut) - 1)) / sum(nilai.values())
        y, q = atas, {}
        for k in urut:
            q[k] = [y, nilai[k] * skala, skala, 0, 0]
            y += nilai[k] * skala + 8
        pos.append(q)
        isi.append(teks(xs[i] + 6, 52, nm, 13, TINTA, 'middle', tebal=True))
    for i, s in enumerate(sisi):
        ur = {k: j for j, k in enumerate(pos[i + 1])}
        for a in pos[i]:
            for (c, b), v in sorted(((k, v) for k, v in s.items() if k[0] == a), key=lambda x: ur[x[0][1]]):
                A, B = pos[i][a], pos[i + 1][b]
                y1, y2, t1, t2 = A[0] + A[3], B[0] + B[4], v * A[2], v * B[2]
                A[3] += t1
                B[4] += t2
                x1, x2 = xs[i] + 12, xs[i + 1]
                m = (x1 + x2) / 2
                isi.append(f'<path d="M{x1:.1f} {y1:.1f}C{m:.1f} {y1:.1f} {m:.1f} {y2:.1f} {x2:.1f} {y2:.1f}V{y2 + t2:.1f}C{m:.1f} {y2 + t2:.1f} '
                           f'{m:.1f} {y1 + t1:.1f} {x1:.1f} {y1 + t1:.1f}z" fill="{WARNA[i]}" fill-opacity=".25"/>')
    for i, q in enumerate(pos):
        for k, (y, t, *_) in q.items():
            isi.append(f'<rect x="{xs[i]:.1f}" y="{y:.1f}" width="12" height="{max(1, t):.1f}" fill="{WARNA[i]}"/>')
            isi.append(teks(xs[i] + (18 if i == n - 1 else -6), y + t / 2 + 4, potong(k, 26), 11, TINTA, 'start' if i == n - 1 else 'end'))
    return svg(L, T, isi, judul)


def simpul_sisi(isi_dok, minimal=2, maks=40, hubung=1):
    """Jaringan kemunculan bersama dari daftar per dokumen: nama, frekuensi, sisi, klaster; None bila terlalu sedikit."""
    f = Counter(k for d in isi_dok for k in set(d))
    pilih = [k for k, v in sorted(f.items(), key=lambda x: (-x[1], x[0])) if v >= minimal][:maks]
    ix = {k: i for i, k in enumerate(pilih)}
    w = Counter()
    for d in isi_dok:
        s = sorted({ix[k] for k in d if k in ix})
        w.update((a, b) for i, a in enumerate(s) for b in s[i + 1:])
    w = {k: v for k, v in w.items() if v >= hubung}
    pakai = sorted({i for k in w for i in k})
    if len(pakai) < 4:
        return None
    u = {i: j for j, i in enumerate(pakai)}
    w = {(u[a], u[b]): v for (a, b), v in w.items()}
    pilih = [pilih[i] for i in pakai]
    return pilih, f, w, jaringan.klaster(len(pilih), w)[0]


def ringkas(s):
    """Rujukan menjadi penulis pertama dan tahun."""
    return ', '.join(x.strip() for x in s.split(',')[:2])


def jejaring(isi_dok, judul, minimal=2, maks=40, label=str, nl=28, hubung=1):
    j = simpul_sisi(isi_dok, minimal, maks, hubung)
    if not j:
        return None
    pilih, f, w, kl = j
    n, L, T = len(pilih), 760, 560
    acak = random.Random(1)
    P = [[acak.random(), acak.random()] for _ in range(n)]
    k0 = 1 / math.sqrt(n)
    for it in range(300):                       # Fruchterman-Reingold
        g = [[(.5 - x) * .6 * k0, (.5 - y) * .6 * k0] for x, y in P]
        for i in range(n):
            for j in range(i):
                dx, dy = P[i][0] - P[j][0], P[i][1] - P[j][1]
                d2 = dx * dx + dy * dy + 1e-6
                c = k0 * k0 / d2
                g[i][0] += dx * c; g[i][1] += dy * c; g[j][0] -= dx * c; g[j][1] -= dy * c
        for (a, b), v in w.items():
            dx, dy = P[a][0] - P[b][0], P[a][1] - P[b][1]
            c = math.sqrt(dx * dx + dy * dy) / k0 * min(2, math.sqrt(v)) * .5
            g[a][0] -= dx * c; g[a][1] -= dy * c; g[b][0] += dx * c; g[b][1] += dy * c
        t = .1 * (1 - it / 300) + .002
        for i in range(n):
            d = math.hypot(*g[i]) or 1
            P[i][0] += g[i][0] / d * min(d, t); P[i][1] += g[i][1] / d * min(d, t)
    for a, (lo, hi) in ((0, (70, L - 70)), (1, (64, T - 30))):
        v = [q[a] for q in P]
        r = {i: j / (n - 1) for j, i in enumerate(sorted(range(n), key=lambda i: v[i]))}
        for i in range(n):
            P[i][a] = lo + (hi - lo) * (.5 * r[i] + .5 * (v[i] - min(v)) / ((max(v) - min(v)) or 1))
    maksf = max(f[k] for k in pilih)
    R = [4 + 14 * math.sqrt(f[k] / maksf) for k in pilih]
    W = lambda c: WARNA[c - 1] if 0 < c <= 8 else ABU
    isi, mw = [], max(w.values())
    for (a, b), v in sorted(w.items(), key=lambda x: x[1]):
        c = W(kl[a]) if kl[a] == kl[b] else ABU
        isi.append(f'<line x1="{P[a][0]:.1f}" y1="{P[a][1]:.1f}" x2="{P[b][0]:.1f}" y2="{P[b][1]:.1f}" stroke="{c}" stroke-opacity=".35" stroke-width="{.6 + 3 * v / mw:.1f}"/>')
    for i in range(n):
        isi.append(f'<circle cx="{P[i][0]:.1f}" cy="{P[i][1]:.1f}" r="{R[i]:.1f}" fill="{W(kl[i])}" stroke="#fff" stroke-width="1.5"><title>{escape(str(label(pilih[i])))}: {f[pilih[i]]}</title></circle>')
    kotak = []
    for i in sorted(range(n), key=lambda i: -f[pilih[i]])[:nl]:
        s = potong(label(pilih[i]), 30)
        l = len(s) * 5.8
        for dy in (R[i] + 11, -R[i] - 4, R[i] + 22, -R[i] - 15):    # taruh di tempat pertama yang kosong
            q = (P[i][0] - l / 2, P[i][1] + dy - 10, P[i][0] + l / 2, P[i][1] + dy + 2)
            if q[1] > 40 and not any(q[0] < z[2] and q[2] > z[0] and q[1] < z[3] and q[3] > z[1] for z in kotak):
                kotak.append(q)
                isi.append(berhalo(min(max(P[i][0], l / 2 + 4), L - l / 2 - 4), P[i][1] + dy, s, 11))
                break
    return svg(L, T, isi, judul)


def irisan(kel, judul, ket):
    """UpSet: kel = {(kode, ...): jumlah} irisan eksklusif, ket = [(kode, nama, total)]"""
    d = sorted(kel.items(), key=lambda x: (-x[1], len(x[0])))
    L, kiri, atas, A = 720, 300, 60, 190
    slot = min(64, (L - kiri - 30) / max(1, len(d)))
    maks = max(v for _, v in d)
    isi, mt = [], max(t for *_, t in ket) or 1
    for i, (g, v) in enumerate(d):
        x, h = kiri + 24 + slot * i, A * v / maks
        isi.append(f'<rect x="{x:.1f}" y="{atas + A - h:.1f}" width="{slot * .5:.1f}" height="{h:.1f}" rx="3" fill="{BIRU}"/>')
        isi.append(teks(x + slot * .25, atas + A - h - 6, v, 12, TINTA, 'middle'))
        ys = []
        for j, (k, _, _) in enumerate(ket):
            y, ada = atas + A + 34 + 30 * j, k in g
            ys += [y] if ada else []
            isi.append(f'<circle cx="{x + slot * .25:.1f}" cy="{y}" r="6" fill="{TINTA if ada else GARIS}"/>')
        if len(ys) > 1:
            isi.append(f'<line x1="{x + slot * .25:.1f}" x2="{x + slot * .25:.1f}" y1="{ys[0]}" y2="{ys[-1]}" stroke="{TINTA}" stroke-width="2.5"/>')
    for j, (k, nm, t) in enumerate(ket):
        y = atas + A + 34 + 30 * j
        p = 70 * t / mt
        isi.append(f'<rect x="{kiri - 8 - p:.1f}" y="{y - 7}" width="{p:.1f}" height="14" rx="2" fill="#84b9f3"/>')
        isi.append(teks(kiri - 14 - p, y + 4, f'{potong(nm, 30)} ({t})', 11.5, TINTA, 'end'))
    return svg(L, atas + A + 34 + 30 * len(ket) + 4, isi, judul)


def alur(tahap, judul):
    """tahap: [(nama tahap, [[baris kotak], ...])]; satu baris berisi satu kotak atau lebih yang sejajar"""
    from gambar import bungkus
    L, kiri, y, isi = 760, 120, 50, []
    for i, (nm, kotak) in enumerate(tahap):
        lb = (L - kiri - 16 - 12 * (len(kotak) - 1)) / len(kotak)
        brs = [[(z, j == 0) for j, b in enumerate(k) for z in bungkus(b, int(lb / 6.1))] for k in kotak]
        t = 16 * max(map(len, brs)) + 18
        isi.append(f'<rect x="16" y="{y}" width="92" height="{t}" rx="6" fill="#0e3d7e"/>')
        nb = bungkus(nm, 13)
        isi += [teks(62, y + t / 2 + 4 - 7 * (len(nb) - 1) + 14 * j, s, 11.5, '#fff', 'middle', tebal=True) for j, s in enumerate(nb)]
        for k, b in enumerate(brs):
            x = kiri + k * (lb + 12)
            isi.append(f'<rect x="{x:.1f}" y="{y}" width="{lb:.1f}" height="{t}" rx="6" fill="#f3f8fe" stroke="#84b9f3"/>')
            isi += [teks(x + lb / 2, y + 21 + 16 * j, s, 11.5, TINTA, 'middle', tebal=tb) for j, (s, tb) in enumerate(b)]
        if i < len(tahap) - 1:
            m = kiri + (L - kiri - 16) / 2
            isi.append(f'<path d="M{m} {y + t}v14" stroke="#555"/><path d="M{m - 5} {y + t + 12}h10l-5 8z" fill="#555"/>')
        y += t + 22
    return svg(L, y - 6, isi, judul)


# ---------- semua grafik ----------
JUDUL = {'id': {
    'sitasi-tahunan': 'Rata-rata sitasi per dokumen per tahun', 'tiga-bidang': 'Negara, kata kunci, dan sumber', 'sumber-teratas': 'Sumber dengan dokumen terbanyak',
    'bradford': 'Sebaran sumber menurut hukum Bradford', 'penulis-teratas': 'Penulis dengan dokumen terbanyak', 'lotka': 'Produktivitas penulis dan hukum Lotka',
    'institusi-teratas': 'Institusi dengan dokumen terbanyak', 'negara-scp-mcp': 'Negara penulis pertama dan kerja sama lintas negara', 'negara-waktu': 'Produksi negara menurut waktu',
    'dokumen-tersitasi': 'Dokumen paling banyak dikutip', 'dokumen-tersitasi-lokal': 'Paling banyak dikutip di dalam korpus', 'rujukan-teratas': 'Rujukan yang paling banyak dipakai korpus',
    'kata-teratas': 'Kata kunci yang paling sering muncul', 'pertumbuhan-kata': 'Pertumbuhan kata kunci', 'tren-topik': 'Tren topik', 'jaringan-kata': 'Jaringan kemunculan bersama kata kunci',
    'ko-sitasi': 'Jaringan ko-sitasi rujukan', 'kolaborasi-negara': 'Jaringan kolaborasi negara', 'kolaborasi-penulis': 'Jaringan kolaborasi penulis',
    'per': 'Sitasi per dokumen per tahun', 'kum': 'Dokumen kumulatif', 'pering': 'Peringkat sumber', 'bag': 'Bagian penulis', 'dokp': 'Dokumen per penulis',
    'amat': 'Teramati', 'teori': 'Teoretis (beta = 2)', 'satu': 'Satu negara (SCP)', 'lintas': 'Lintas negara (MCP)', 'neg': 'Negara', 'kk': 'Kata kunci', 'sb': 'Sumber',
    'ket': 'Titik: median tahun, ukurannya sebanding jumlah dokumen. Garis: kuartil pertama sampai ketiga.'}}
JUDUL['en'] = dict(JUDUL['id'], **{
    'sitasi-tahunan': 'Average citations per document per year', 'tiga-bidang': 'Countries, keywords, and sources', 'sumber-teratas': 'Most relevant sources', 'bradford': "Core sources by Bradford's law",
    'penulis-teratas': 'Most productive authors', 'lotka': "Author productivity and Lotka's law", 'institusi-teratas': 'Most relevant affiliations', 'negara-scp-mcp': "First authors' countries and collaboration",
    'negara-waktu': "Countries' production over time", 'dokumen-tersitasi': 'Most globally cited documents', 'dokumen-tersitasi-lokal': 'Most locally cited documents', 'rujukan-teratas': 'Most cited references',
    'kata-teratas': 'Most frequent keywords', 'pertumbuhan-kata': 'Keyword growth', 'tren-topik': 'Trend topics', 'jaringan-kata': 'Keyword co-occurrence network', 'ko-sitasi': 'Co-citation network',
    'kolaborasi-negara': 'Country collaboration network', 'kolaborasi-penulis': 'Author collaboration network', 'per': 'Citations per document per year', 'kum': 'Cumulative documents', 'pering': 'Source rank',
    'bag': 'Share of authors', 'dokp': 'Documents per author', 'amat': 'Observed', 'teori': 'Theoretical (beta = 2)', 'satu': 'Single country (SCP)', 'lintas': 'Multiple countries (MCP)', 'neg': 'Country',
    'kk': 'Keyword', 'sb': 'Source', 'ket': 'Dot: median year, sized by documents. Line: first to third quartile.'})


def semua(rek, kata, rujukan, internal, institusi, bhs, tahun_ini):
    """{nama: svg}. rek: korpus yang dipetakan; kata, rujukan, institusi: daftar per dokumen; internal: [(id pengutip, id dikutip)]"""
    J, h = JUDUL[bhs], {}
    bg = lambda s: [x for x in s.split('; ') if x]
    ok = [i for i, r in enumerate(rek) if r['tahun']]
    th = [int(rek[i]['tahun']) for i in ok]
    thn = list(range(min(th), max(th) + 1))
    top = lambda c, n=12: sorted(c.items(), key=lambda x: (-x[1], x[0]))[:n]
    h['produksi-tahunan'] = kolom_tahun([(t, th.count(t)) for t in thn], bhs)
    d = [(t, [int(rek[i]['kutipan'] or 0) for i in ok if int(rek[i]['tahun']) == t]) for t in thn]
    d = [(t, round(sum(v) / len(v) / max(1, tahun_ini - t + 1), 1)) for t, v in d if v]
    if len(d) > 1:
        h['sitasi-tahunan'] = garis([('', d)], J['sitasi-tahunan'], J['per'])
    sb = Counter(r['sumber'] for r in rek if r['sumber'])
    penulis, negara = [bg(r['penulis']) for r in rek], [bg(r['negara']) for r in rek]
    for nm, c in (('sumber-teratas', sb), ('penulis-teratas', Counter(x for p in penulis for x in set(p))),
                  ('institusi-teratas', Counter(x for p in institusi for x in set(p))), ('kata-teratas', Counter(x for p in kata for x in p))):
        if c and top(c)[0][1] > 1:
            h[nm] = batang(top(c), J[nm])
    if len(sb) > 5:
        k, z = 0, []
        for i, (_, v) in enumerate(top(sb, len(sb)), 1):
            k += v
            z.append((i, k))
        h['bradford'] = garis([('', z[::max(1, len(z) // 14)])], J['bradford'], J['kum'], J['pering'])
    f = Counter(Counter(x for p in penulis for x in set(p)).values())
    if len(f) > 1:
        n, z6 = sum(f.values()), sum(1 / i ** 2 for i in range(1, 51))
        ks = range(1, max(f) + 1)
        h['lotka'] = garis([(J['amat'], [(k, f[k] / n) for k in ks]), (J['teori'], [(k, 1 / k ** 2 / z6) for k in ks])], J['lotka'], J['bag'], J['dokp'], persen=True, putus=(1,))
    s1 = Counter(n[0] for n in negara if len(n) == 1)
    s2 = Counter(n[0] for n in negara if len(n) > 1)
    if s1 or s2:
        h['negara-scp-mcp'] = bertumpuk([(k, s1[k], s2[k]) for k, _ in top(s1 + s2)], (J['satu'], J['lintas']), J['negara-scp-mcp'])

    def tumbuh(l, n=6):
        c = Counter(x for v in l for x in set(v))
        return [(k, [(t, sum(1 for i in ok if int(rek[i]['tahun']) <= t and k in l[i])) for t in thn]) for k, _ in top(c, n)]
    if len(thn) > 1:
        for nm, l, n in (('negara-waktu', negara, 6), ('pertumbuhan-kata', kata, 8)):
            if any(l):
                h[nm] = garis(tumbuh(l, n), J[nm], J['kum'])
    jd = lambda r: f"{(bg(r['penulis']) or ['?'])[0].rsplit(' ', 1)[0]} ({r['tahun']}) {r['judul']}"
    d = sorted(rek, key=lambda r: -int(r['kutipan'] or 0))[:12]
    if d and int(d[0]['kutipan'] or 0):
        h['dokumen-tersitasi'] = batang([(jd(r), int(r['kutipan'] or 0)) for r in d], J['dokumen-tersitasi'])
    c, per = Counter(b for _, b in internal), {r['id']: r for r in rek}
    if len(c) >= 3:
        h['dokumen-tersitasi-lokal'] = batang([(jd(per[k]), v) for k, v in top(c)], J['dokumen-tersitasi-lokal'])
    c = Counter(x for v in rujukan for x in set(v))
    if c and top(c)[0][1] > 1:
        h['rujukan-teratas'] = batang(top(c, 14), J['rujukan-teratas'])
    c = Counter(x for v in kata for x in v)
    batas, gr = max(2, math.ceil(len(rek) / 50)), {}
    for k in (k for k, v in c.items() if v >= batas):
        t = sorted(int(rek[i]['tahun']) for i in ok if k in kata[i])
        if t:
            q = lambda p: t[max(0, math.ceil(p * len(t)) - 1)]
            gr.setdefault(q(.5), []).append((k, len(t), q(.25), q(.5), q(.75)))
    d = [x for m in sorted(gr, reverse=True) for x in sorted(gr[m], key=lambda x: (-x[1], x[0]))[:7]]
    if len(d) > 3 and len(thn) > 1:
        h['tren-topik'] = tren(d[:28], J['tren-topik'], J['ket'])
    N, K, S = ([k for k, _ in top(Counter(x for v in l for x in set(v)), n)] for l, n in ((negara, 8), (kata, 10), ([[r['sumber']] for r in rek if r['sumber']], 8)))
    if len(N) > 1 and len(K) > 2 and len(S) > 1:
        a = Counter((x, y) for u, v in zip(negara, kata) for x in u if x in N for y in v if y in K)
        b = Counter((y, r['sumber']) for r, v in zip(rek, kata) if r['sumber'] in S for y in v if y in K)
        if a and b:
            h['tiga-bidang'] = alir([(J['neg'], N), (J['kk'], K), (J['sb'], S)], [a, b], J['tiga-bidang'])
    mk = max(2, math.ceil(len(rek) * .02))
    for nm, l, kw in (('jaringan-kata', kata, {'minimal': mk}), ('ko-sitasi', rujukan, {'minimal': 3, 'label': ringkas, 'hubung': 2}),
                      ('kolaborasi-negara', negara, {'minimal': 1, 'nl': 40}), ('kolaborasi-penulis', penulis, {'maks': 60, 'nl': 40})):
        g = jejaring(l, J[nm], **kw)
        if g:
            h[nm] = g
    return h

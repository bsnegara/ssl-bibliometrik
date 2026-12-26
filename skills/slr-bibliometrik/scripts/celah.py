"""Mencari kandidat celah riset dari data, bukan dari kesan. Setiap kandidat membawa bukti dan id dokumennya."""
import re
from collections import Counter
from itertools import combinations

PERNYATAAN = re.compile(
    r'\b(future (?:work|research|stud)|further (?:research|stud|investigation|work)|remains? (?:unclear|unexplored|'
    r'limited|scarce|underexplored|a challenge|challenging|an open)|little is known|few studies|limited (?:research|'
    r'studies|evidence|attention)|lack of (?:research|studies|evidence|empirical|consensus|standard)|research gap|'
    r'under-?(?:explored|studied|researched)|has not been|have not been|not yet been|overlook|neglect|'
    r'penelitian (?:selanjutnya|lanjutan|mendatang)|belum (?:banyak|pernah|ada)|masih (?:terbatas|jarang|sedikit)|'
    r'celah penelitian)', re.I)


def pasangan_kata(kata, fk, umum=.4, maks=15):
    """Pasangan kata kunci yang masing-masing sering, tetapi jarang atau tidak pernah muncul bersama."""
    n = len(kata)
    pil = [k for k, v in fk.most_common(45) if v >= max(4, n * .025) and v <= umum * n]
    ada = [set(d) for d in kata]
    h = []
    for a, b in combinations(pil, 2):
        if set(a.split()) & set(b.split()):             # "ai ethics" dan "ai literacy" hampir pasti bersinggungan
            continue
        harap = fk[a] * fk[b] / n
        o = sum(1 for d in ada if a in d and b in d)
        if harap >= 1.5 and o <= .34 * harap:
            h.append({'a': a, 'b': b, 'n_a': fk[a], 'n_b': fk[b], 'bersama': o, 'harapan': round(harap, 1)})
    return sorted(h, key=lambda x: x['bersama'] - x['harapan'])[:maks]


def jembatan(lab, bobot, k_dok):
    """Rasio kaitan nyata terhadap harapan untuk setiap pasangan klaster, beserta dokumen penghubungnya."""
    der, antar, tepi = Counter(), Counter(), Counter()
    for (i, j), w in bobot.items():
        a, b = lab[i], lab[j]
        if not a or not b:
            continue
        der[a] += w
        der[b] += w
        if a != b:
            antar[tuple(sorted((a, b)))] += w
            tepi[(i, b)] += w
            tepi[(j, a)] += w
    m2 = sum(der.values())
    h = []
    for a, b in combinations(sorted(der), 2):
        harap = der[a] * der[b] / m2
        hub = sorted(((w, i) for (i, c), w in tepi.items() if (lab[i], c) in ((a, b), (b, a))), reverse=True)[:3]
        h.append({'klaster': [a, b], 'rasio': round(antar[(a, b)] / harap, 2) if harap else 0,
                  'penghubung': [k_dok[i] for _, i in hub]})
    return sorted(h, key=lambda x: x['rasio'])


def arah(rek, kata, fk):
    """Kata kunci yang porsinya naik atau turun pada paruh waktu terakhir."""
    th = sorted(int(r['tahun']) for r in rek if r['tahun'])
    batas = th[len(th) * 2 // 3]
    if batas == th[0]:
        return None, [], []
    baru = [bool(r['tahun']) and int(r['tahun']) >= batas for r in rek]
    nb, nl = sum(baru), len(rek) - sum(baru)
    h = []
    for k, v in fk.items():
        if v < 4 or not nl or not nb:
            continue
        b = sum(1 for d, x in zip(kata, baru) if x and k in d)
        h.append({'kata': k, 'awal': v - b, 'akhir': b, 'selisih': round(100 * b / nb - 100 * (v - b) / nl, 1)})
    h.sort(key=lambda x: -x['selisih'])
    return batas, [x for x in h if x['selisih'] > 0][:10], [x for x in h[::-1] if x['selisih'] < 0][:10]


def pernyataan(rek, maks=60):
    """Kalimat dalam abstrak yang menyebut keterbatasan atau penelitian lanjutan, dikutip apa adanya."""
    h = []
    for r in sorted(rek, key=lambda r: -int(r['tahun'] or 0)):
        for k in re.split(r'(?<=[.!?])\s+(?=[A-Z])', r['abstrak']):
            if PERNYATAAN.search(k) and 40 < len(k) < 500:
                h.append({'id': r['id'], 'tahun': r['tahun'], 'kalimat': k})
    return h[:maks]


def matriks_kosong(baris, a, b):
    """Tabel silang dua kolom ekstraksi: sel kosong adalah gabungan yang belum ada studinya."""
    pisah = lambda s: [x.strip().lower() for x in re.split(r'[;,/]', s or '')
                       if x.strip() and x.strip().lower() != 'tidak dilaporkan']
    fa, fb, sel = Counter(), Counter(), {}
    for r in baris:
        for x in set(pisah(r.get(a))):
            fa[x] += 1
        for y in set(pisah(r.get(b))):
            fb[y] += 1
        for x in set(pisah(r.get(a))):
            for y in set(pisah(r.get(b))):
                sel.setdefault((x, y), []).append(r['id'])
    ka, kb = [x for x, _ in fa.most_common(10)], [y for y, _ in fb.most_common(10)]
    return {'kolom': [a, b], 'baris': ka, 'lajur': kb,
            'sel': [[len(sel.get((x, y), [])) for y in kb] for x in ka],
            'kosong': [[x, y] for x in ka for y in kb if (x, y) not in sel and fa[x] > 1 and fb[y] > 1]}

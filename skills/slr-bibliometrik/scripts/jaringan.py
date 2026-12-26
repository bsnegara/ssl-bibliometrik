"""Jaringan dan klaster tanpa pustaka tambahan."""
import math, random
from collections import Counter, defaultdict
from itertools import combinations


def _pindah(tet, m2, res, acak):
    """Satu tahap pemindahan simpul Louvain. tet[i] = {j: bobot}, tet[i][i] = dua kali bobot dalam."""
    n = len(tet)
    k = [sum(t.values()) for t in tet]
    kom, tot, ubah = list(range(n)), k[:], False
    urut = list(range(n))
    while True:
        acak.shuffle(urut)
        gerak = 0
        for i in urut:
            w = defaultdict(float)
            for j, b in tet[i].items():
                if j != i:
                    w[kom[j]] += b
            asal = kom[i]
            tot[asal] -= k[i]
            baik, nilai = asal, w.get(asal, 0) - res * tot[asal] * k[i] / m2
            for c in sorted(w):
                v = w[c] - res * tot[c] * k[i] / m2
                if v > nilai + 1e-12:
                    baik, nilai = c, v
            tot[baik] += k[i]
            if baik != asal:
                kom[i], gerak, ubah = baik, gerak + 1, True
        if not gerak:
            return kom, ubah


def louvain(n, sisi, res=1.0, benih=0):
    acak = random.Random(benih)
    tet = [dict() for _ in range(n)]
    for (a, b), w in sisi.items():
        tet[a][b] = tet[b][a] = w
    m2 = 2 * sum(sisi.values())
    ang = list(range(n))
    if not m2:
        return ang
    while True:
        kom, ubah = _pindah(tet, m2, res, acak)
        if not ubah:
            return ang
        no = {c: i for i, c in enumerate(sorted(set(kom)))}
        baru = [defaultdict(float) for _ in no]
        for i, t in enumerate(tet):
            for j, w in t.items():
                baru[no[kom[i]]][no[kom[j]]] += w
        ang = [no[kom[a]] for a in ang]
        tet = [dict(t) for t in baru]


def modularitas(sisi, ang, res=1.0):
    m = sum(sisi.values())
    if not m:
        return 0.0
    dalam, der = defaultdict(float), defaultdict(float)
    for (a, b), w in sisi.items():
        der[ang[a]] += w
        der[ang[b]] += w
        if ang[a] == ang[b]:
            dalam[ang[a]] += w
    return sum(dalam[c] / m - res * (der[c] / (2 * m)) ** 2 for c in der)


def ari(a, b):
    """Adjusted Rand index dua pembagian klaster."""
    p = lambda x: x * (x - 1) / 2
    s, x, y = (sum(p(v) for v in Counter(z).values()) for z in (zip(a, b), a, b))
    t = p(len(a))
    harap = x * y / t if t else 0
    atas = (x + y) / 2
    return 1.0 if atas == harap else (s - harap) / (atas - harap)


def klaster(n, sisi, res=1.0, ulang=20, min_anggota=1):
    """(label 1..k menurut ukuran, 0 = tanpa klaster; modularitas; kestabilan; jumlah yang digabung)"""
    if len(sisi) > 100000:
        ulang = 5
    coba = [louvain(n, sisi, res, b) for b in range(ulang)]
    terbaik = max(coba, key=lambda a: modularitas(sisi, a, res))
    terhubung = {x for s in sisi for x in s}
    idx = sorted(terhubung)
    stabil = sum(ari([terbaik[i] for i in idx], [c[i] for i in idx]) for c in coba) / len(coba) if idx else 0
    ang = {i: terbaik[i] for i in idx}
    gabung = 0
    while True:                                 # klaster kecil masuk ke tetangga terdekatnya
        ukur = Counter(ang.values())
        kecil = [c for c in sorted(ukur, key=lambda c: (ukur[c], c)) if ukur[c] < min_anggota]
        kait = None
        for c in kecil:
            w = Counter()
            for (a, b), v in sisi.items():
                if (ang.get(a) == c) != (ang.get(b) == c) and a in ang and b in ang:
                    w[ang[b] if ang[a] == c else ang[a]] += v / ukur[ang[b] if ang[a] == c else ang[a]]
            if w:
                kait = (c, w.most_common(1)[0][0])
                break
        if not kait:
            for c in kecil:                     # tidak terhubung ke mana pun
                ang = {i: v for i, v in ang.items() if v != c}
            break
        gabung += 1
        ang = {i: kait[1] if v == kait[0] else v for i, v in ang.items()}
    ukur = Counter(ang.values())
    pertama = {}
    for i in idx:
        if i in ang:
            pertama.setdefault(ang[i], i)
    no = {c: i for i, c in enumerate(sorted(ukur, key=lambda c: (-ukur[c], pertama[c])), 1)}
    lab = [no[ang[i]] if i in ang else 0 for i in range(n)]
    return lab, modularitas(sisi, terbaik, res), stabil, gabung


def kopling(ref):
    """Kopling bibliografis: jumlah referensi bersama, dan bobot kosinusnya."""
    balik = defaultdict(list)
    for i, s in enumerate(ref):
        for r in s:
            balik[r].append(i)
    sama = Counter()
    for ds in balik.values():
        for p in combinations(ds, 2):
            sama[p] += 1
    return sama, {(a, b): v / math.sqrt(len(ref[a]) * len(ref[b])) for (a, b), v in sama.items()}


def kemunculan_bersama(dok, pilih):
    """Indeks ekuivalensi c_ij^2 / (c_i c_j) antar kata kunci."""
    no = {k: i for i, k in enumerate(pilih)}
    f, b = Counter(), Counter()
    for d in dok:
        k = sorted({no[x] for x in d if x in no})
        f.update(k)
        b.update(combinations(k, 2))
    return b, {(i, j): v * v / (f[i] * f[j]) for (i, j), v in b.items()}


def kappa(a, b):
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum(a.count(k) * b.count(k) for k in set(a) | set(b)) / n ** 2
    return None if pe == 1 else (po - pe) / (1 - pe)

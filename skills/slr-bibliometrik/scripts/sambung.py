"""Sambungan ke VOSviewer Online (satu berkas HTML) dan bibliometrix/biblioshiny di R."""
import csv, json, os

SINI = os.path.dirname(os.path.abspath(__file__))
ASET = os.path.join(SINI, '..', 'aset', 'vosviewer-online.js')


def vos_json(simpul, sisi, klaster, judul, ket, templat=''):
    """simpul: [{id,label,cluster,weights,scores,...}], sisi: {(a, b): kekuatan} memakai indeks simpul"""
    return {'network': {'items': simpul,
                        'links': [{'source_id': a + 1, 'target_id': b + 1, 'strength': v} for (a, b), v in sisi.items()],
                        'clusters': [{'cluster': c, 'label': n} for c, n in klaster.items()]},
            'config': {'parameters': {'item_size_variation': 0.5, 'max_label_length': 40},
                       'templates': {'item_description': templat} if templat else {}},
            'info': {'title': judul, 'description': ket}}


def vos_html(data, judul):
    js = open(ASET, encoding='utf-8').read().replace('</script', '<\\/script')
    d = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            f'initial-scale=1"><title>{judul.replace("<", "")}</title><style>html,body,#root{{height:100%;margin:0}}</style>'
            f'</head><body><div id="root"><p style="font:16px Arial;padding:24px">Peta sedang dimuat. Bila tulisan ini tidak hilang, '
            f'unduh berkas ini lalu buka di Chrome, Edge, atau Firefox.</p></div><script type="application/json" id="data">{d}</script>'
            f'<script>{js}</script></body></html>')


def tulis_bibliometrix(path, rek, ref, kata):
    """Tabel dengan nama kolom bibliometrix. ref dan kata: referensi terbaca dan kata kunci yang sudah disatukan, per rekaman."""
    kep = ['AU', 'TI', 'SO', 'JI', 'DT', 'LA', 'DE', 'ID', 'AB', 'C1', 'RP', 'CR', 'TC', 'PY', 'DI', 'UT', 'DB', 'AU_CO', 'AU1_CO', 'KW']
    with open(path, 'w', newline='', encoding='utf-8') as b:
        w = csv.writer(b)
        w.writerow(kep)
        for r, cr, kw in zip(rek, ref, kata):
            t = lambda k: r[k].replace('; ', ';').upper()
            c1 = t('afiliasi') or ';'.join(f'TIDAK DIKETAHUI, {n.upper()}' for n in r['negara'].split('; ') if n)
            neg = [{'UNITED STATES': 'USA', 'SOUTH KOREA': 'KOREA'}.get(n, n) for n in t('negara').split(';')]
            w.writerow([t('penulis'), r['judul'].upper(), r['sumber'].upper(), r['sumber'].upper(), r['jenis'].upper(),
                        r['bahasa'].upper(), t('kata_kunci'), t('kata_indeks'), r['abstrak'].upper(), c1,
                        c1.split(';')[0], ';'.join(x.replace(';', ',').upper() for x in cr), r['kutipan'] or 0,
                        r['tahun'], r['doi'], r['id'], 'ISI', ';'.join(neg), neg[0], ';'.join(kw)])



def r_skrip(bhs):
    """Skrip R lengkap; gambarnya memakai bahasa yang sama dengan peta."""
    s = open(os.path.join(SINI, '..', 'aset', 'analisis.R'), encoding='utf-8').read()
    return s.replace('BHS <- "id"', f'BHS <- "{bhs}"', 1)

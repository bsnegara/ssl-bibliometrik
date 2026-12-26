"""Sambungan ke VOSviewer Online (satu berkas HTML) dan bibliometrix/biblioshiny di R."""
import copy, csv, json, os, pathlib, shutil, subprocess, tempfile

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


def cari_peramban():
    """Chrome, Chromium, atau Edge yang terpasang; None bila tidak ada."""
    for x in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome', 'microsoft-edge', 'msedge'):
        if shutil.which(x):
            return shutil.which(x)
    letak = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
             '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/opt/pw-browsers/chromium']
    for d in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
        letak += [os.path.join(os.environ.get(d, ''), *x) for x in (
            ('Google', 'Chrome', 'Application', 'chrome.exe'), ('Microsoft', 'Edge', 'Application', 'msedge.exe'))]
    return next((x for x in letak if os.path.isfile(x)), None)


def vos_gambar(data, path, sebutan, peramban):
    """Memotret peta VOSviewer Online tanpa tombolnya. Legenda memotong nama panjang, jadi klaster ditulis dengan nomor."""
    d = copy.deepcopy(data)
    d['config']['parameters'].update(simple_ui=True, max_label_length=30, zoom_level=0.88)
    for x in d['network']['clusters']:
        x['label'] = x['label'] if x['label'] == 'Tanpa klaster' else f'{sebutan} {x["cluster"]}'
    t = tempfile.mkdtemp()
    try:
        f, g = os.path.join(t, 'peta.html'), os.path.join(t, 'peta.png')
        with open(f, 'w', encoding='utf-8') as b:
            b.write(vos_html(d, 'VOSviewer').replace('</style>', 'button,[class*=open-button],[class*=zoom-panel]{display:none!important}'
                    # keterangan dan legenda dipindah ke bawah peta supaya tidak menutupi simpul
                    '#root,.fullscreen{height:570px!important}#root *{overflow:visible!important}'
                    '[class*=info-panel],[class*=legend-panel]{transform:translateY(66px);box-shadow:none!important}</style>', 1))
        h = os.path.join(t, 'bingkai.html')     # ukuran tetap; tanpa ini kanvas ikut tertarik saat jendela disesuaikan
        with open(h, 'w', encoding='utf-8') as b:
            b.write('<!DOCTYPE html><style>html,body{margin:0;overflow:hidden}iframe{border:0;display:block;width:880px;'
                    'height:640px}</style><iframe src="peta.html"></iframe>')
        akar = ['--no-sandbox'] if hasattr(os, 'geteuid') and os.geteuid() == 0 else []
        try:
            subprocess.run([peramban, '--headless=new', *akar, '--hide-scrollbars', '--disable-background-networking',
                            '--disable-component-update', '--no-first-run', f'--user-data-dir={os.path.join(t, "profil")}',
                            '--force-device-scale-factor=2', '--window-size=880,640', '--virtual-time-budget=8000',
                            f'--screenshot={g}', pathlib.Path(h).as_uri()], capture_output=True, timeout=90)
        except (OSError, subprocess.TimeoutExpired):
            return False
        if not os.path.exists(g) or os.path.getsize(g) < 40000:     # halaman kosong jauh lebih kecil
            return False
        shutil.copyfile(g, path)
    finally:
        shutil.rmtree(t, ignore_errors=True)          # peramban di Windows kadang belum melepas profilnya
    return True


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

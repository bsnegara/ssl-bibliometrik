"""Membaca ekspor basis data menjadi satu bentuk rekaman, lalu menandai duplikat."""
import csv, difflib, hashlib, io, json, os, re, time, unicodedata
import urllib.error, urllib.parse, urllib.request

csv.field_size_limit(10 ** 9)

KOLOM = ['id', 'judul', 'penulis', 'tahun', 'sumber', 'jenis', 'bahasa', 'doi', 'kutipan', 'abstrak',
         'kata_kunci', 'kata_indeks', 'negara', 'afiliasi', 'referensi', 'ref_openalex', 'id_openalex', 'ditarik', 'asal', 'url', 'pdf']
PISAH_REF = ' || '

# nama kolom (huruf kecil) dari Scopus, bibliometrix, Publish or Perish, dan ekspor umum
ALIAS = {
    'judul': ('title', 'ti', 'titles', 'article title', 'document title'),
    'penulis': ('authors', 'au', 'author', 'author names'),
    'tahun': ('year', 'py', 'publication year', 'pubyear'),
    'sumber': ('source title', 'so', 'journal', 'publication', 'source', 'publication title', 'journal/book'),
    'jenis': ('document type', 'dt', 'type', 'publication type'),
    'bahasa': ('language of original document', 'la', 'language'),
    'doi': ('doi', 'di'),
    'kutipan': ('cited by', 'tc', 'cites', 'times cited', 'citations', 'times cited, all databases'),
    'abstrak': ('abstract', 'ab', 'ab_raw'),
    'kata_kunci': ('author keywords', 'de', 'keywords'),
    'kata_indeks': ('index keywords', 'indexed keywords', 'id', 'keywords plus'),
    'referensi': ('references', 'cr', 'cited references'),
    'afiliasi': ('affiliations', 'c1', 'c1raw', 'addresses', 'authors with affiliations'),
    'url': ('link', 'url', 'articleurl', 'article url'),
}

BAHASA = {'en': 'english', 'eng': 'english', 'id': 'indonesian', 'ind': 'indonesian', 'ms': 'malay', 'may': 'malay',
          'zh': 'chinese', 'chi': 'chinese', 'es': 'spanish', 'spa': 'spanish', 'pt': 'portuguese',
          'por': 'portuguese', 'fr': 'french', 'fre': 'french', 'de': 'german', 'ger': 'german', 'ru': 'russian',
          'rus': 'russian', 'ja': 'japanese', 'jpn': 'japanese', 'ko': 'korean', 'kor': 'korean', 'ar': 'arabic',
          'tr': 'turkish', 'tur': 'turkish', 'it': 'italian', 'ita': 'italian', 'fa': 'persian', 'pl': 'polish'}

NEGARA = dict(x.split('=') for x in (
    'ID=Indonesia|MY=Malaysia|SG=Singapore|TH=Thailand|VN=Vietnam|PH=Philippines|BN=Brunei|CN=China|HK=Hong Kong|'
    'TW=Taiwan|JP=Japan|KR=South Korea|IN=India|PK=Pakistan|BD=Bangladesh|LK=Sri Lanka|NP=Nepal|IR=Iran|IQ=Iraq|'
    'SA=Saudi Arabia|AE=United Arab Emirates|QA=Qatar|KW=Kuwait|OM=Oman|JO=Jordan|LB=Lebanon|IL=Israel|TR=Turkey|'
    'EG=Egypt|MA=Morocco|TN=Tunisia|DZ=Algeria|NG=Nigeria|GH=Ghana|KE=Kenya|ET=Ethiopia|ZA=South Africa|'
    'US=United States|CA=Canada|MX=Mexico|BR=Brazil|AR=Argentina|CL=Chile|CO=Colombia|PE=Peru|EC=Ecuador|'
    'CR=Costa Rica|GB=United Kingdom|IE=Ireland|FR=France|DE=Germany|NL=Netherlands|BE=Belgium|LU=Luxembourg|'
    'CH=Switzerland|AT=Austria|IT=Italy|ES=Spain|PT=Portugal|GR=Greece|CY=Cyprus|MT=Malta|SE=Sweden|NO=Norway|'
    'DK=Denmark|FI=Finland|IS=Iceland|PL=Poland|CZ=Czech Republic|SK=Slovakia|HU=Hungary|RO=Romania|BG=Bulgaria|'
    'RS=Serbia|HR=Croatia|SI=Slovenia|EE=Estonia|LV=Latvia|LT=Lithuania|UA=Ukraine|RU=Russia|KZ=Kazakhstan|'
    'UZ=Uzbekistan|AU=Australia|NZ=New Zealand|MO=Macao|UY=Uruguay|CU=Cuba|SD=Sudan|UG=Uganda|TZ=Tanzania|'
    'YE=Yemen|SY=Syria|PS=Palestine|LY=Libya|MM=Myanmar|KH=Cambodia|LA=Laos|MN=Mongolia|GE=Georgia|AM=Armenia|'
    'AZ=Azerbaijan|BY=Belarus|CM=Cameroon|SN=Senegal|ZW=Zimbabwe|BA=Bosnia and Herzegovina|MK=North Macedonia'
).split('|'))
SAMA_NEGARA = {'usa': 'United States', 'united states of america': 'United States', 'england': 'United Kingdom',
               'scotland': 'United Kingdom', 'wales': 'United Kingdom', 'north ireland': 'United Kingdom',
               'northern ireland': 'United Kingdom', 'uk': 'United Kingdom', 'peoples r china': 'China',
               'korea': 'South Korea', 'republic of korea': 'South Korea', 'viet nam': 'Vietnam',
               'russian federation': 'Russia', 'u arab emirates': 'United Arab Emirates', 'turkiye': 'Turkey',
               'czechia': 'Czech Republic', 'brunei darussalam': 'Brunei', 'macau': 'Macao'}
NAMA_NEGARA = {v.lower(): v for v in NEGARA.values()} | SAMA_NEGARA


class LayananGagal(Exception):
    pass


def bersih(s):
    s = re.sub(r'<[^<>]{1,40}>', '', '' if s is None else str(s))
    s = re.sub(r'\s+', ' ', s).strip()
    return '' if s in ('NA', 'N/A', 'nan', 'None') else s


def kunci(s):
    s = unicodedata.normalize('NFKD', s or '')
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[\W_]+', '', s).lower()


def rapikan_doi(s):
    m = re.search(r'10\.\d{4,9}/[^\s"<>]+', s or '')
    return m[0].rstrip('.,;').lower() if m else ''


PARTIKEL = {'van', 'von', 'de', 'der', 'den', 'di', 'da', 'dos', 'del', 'la', 'le', 'ten', 'ter', 'bin', 'binti'}


def nama(s):
    """'Pooch, Eduardo H.' / 'Pooch E.H.' / 'Eduardo H. Pooch' -> 'Pooch EH'."""
    s = bersih(re.sub(r'\(\d+\)', '', s)).strip(' ,;')
    if not s:
        return ''
    if ',' in s:
        akhir, depan = [x.strip() for x in s.split(',', 1)]
    else:
        m = re.match(r"^(.+?)\s+((?:[A-Z]\.?-?){1,5})$", s)
        if m:
            akhir, depan = m[1], m[2]
        else:
            b = s.split()
            i = len(b) - 1
            while i > 1 and b[i - 1].lower() in PARTIKEL:       # Nees Jan van Eck -> van Eck NJ
                i -= 1
            akhir, depan = ' '.join(b[i:]), ' '.join(b[:i])
    if re.fullmatch(r'(?:[A-Z]\.?[\s-]?){1,5}', depan):
        inisial = re.sub(r'[^A-Z]', '', depan)
    else:
        inisial = ''.join(k[0] for k in re.findall(r'\w+', depan)).upper()
    return f'{akhir} {inisial}'.strip()


def negara_dari(alamat):
    hasil = []
    for a in re.split(r';\s*', re.sub(r'\[[^\]]*\]', '', alamat or '')):
        akhir = re.sub(r'[^a-z ]', '', kunci_kata(a.split(',')[-1])).strip()
        n = NAMA_NEGARA.get(akhir) or ('United States' if akhir.endswith('usa') else '')
        if n and n not in hasil:
            hasil.append(n)
    return hasil


def kunci_kata(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', s).strip()


def institusi(alamat):
    """Nama lembaga dari tiap alamat, tanpa jurusan dan kota."""
    h = []
    for a in alamat.split(';'):
        b = [x.strip() for x in a.split(',') if x.strip()]
        for pola in (r'univ', r'institut|politek|polytech|college|academy|hospital|laborator|school|research|ltd|inc'):
            c = next((x for x in b if re.search(pola, x, re.I)), None)
            if c:
                break
        c = c or (b[0] if len(b) > 1 else '')
        if c and c not in h:
            h.append(c)
    return h


# ---------- daftar pustaka ----------
INISIAL = r"(?:(?:[A-Z]|[A-Z][a-z]|[A-Z]\.?[a-z])\.[-\s]?){1,5}"
HANYA_NAMA = re.compile(rf"^(?:[^\d,:]{{1,45}}?(?:\.,)?\s{INISIAL}(?:,?\s?(?:Jr|Sr|I{{2,3}})\.?)?|et al\.?)$")
AWAL_NAMA = re.compile(rf"^(?:[^\d,:]{{1,45}}?(?:\.,)?\s{INISIAL}(?:,|$)\s*|et al\.?,?\s*)+")


def pecah_referensi(cr):
    """Scopus memakai ';' untuk memisah penulis dan juga referensi. Potongan yang hanya berisi nama
    digabung ke referensi sesudahnya."""
    hasil, tunggu = [], []
    for p in re.split(r';\s*', cr or ''):
        p = p.strip()
        if not p:
            continue
        tunggu.append(p)
        # nama lengkap tanpa koma dan angka, misalnya "Kiranyaz Serkan"
        if not HANYA_NAMA.match(p) and (re.search(r'[\d,:]', p) or len(p.split()) > 5):
            hasil.append('; '.join(tunggu))
            tunggu = []
    return hasil


def kunci_referensi(r):
    """Kunci pencocokan: DOI bila ada, kalau tidak 45 huruf pertama judul."""
    if re.fullmatch(r'W\d+', r):
        return r
    doi = rapikan_doi(r)
    if doi and re.search(r'\bDOI\b', r):
        return doi
    if re.match(r"^[^,]+, (?:19|20)\d{2}, ", r):      # Web of Science: penulis, tahun, sumber, V, P
        return kunci(','.join(r.split(',')[:5]))
    ekor = r.split('; ')[-1]
    if '; ' in r and ', ' in ekor:                     # potongan terakhir diawali penulis terakhir
        ekor = ekor.split(', ', 1)[1]
    ekor = AWAL_NAMA.sub('', ekor)
    k = kunci(ekor)
    # tanpa judul, kunci memakai seluruh teks; sisa seperti '(2019)' diabaikan
    return k[:45] if len(k) >= 12 else kunci(r)[:60] if len(kunci(r)) >= 12 else ''


def label_referensi(r):
    """Label seragam 'PENULIS, TAHUN, JUDUL' dari satu referensi Scopus atau Web of Science."""
    if re.match(r"^[^,]+, (?:19|20)\d{2}, ", r):
        return r
    ekor = r.split('; ')[-1]
    if '; ' in r and ', ' in ekor:
        ekor = ekor.split(', ', 1)[1]
    ekor = AWAL_NAMA.sub('', ekor)
    th = re.findall(r'\(((?:19|20)\d{2})\)', r)
    jdl = re.split(r', (?=[A-Z0-9])|\. (?=[A-Z])', ekor)[0].strip(' ,.')
    return f"{nama(r.split('; ')[0].split(',')[0])}, {th[-1] if th else 'NA'}, {jdl[:80].replace(',', '')}"


# ---------- pembaca berkas ----------
def baca_teks(path):
    b = open(path, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16')
    try:
        return b.decode('utf-8-sig')
    except UnicodeDecodeError:
        return b.decode('cp1252', 'replace')


def rekaman(**k):
    r = dict.fromkeys(KOLOM, '')
    r.update({a: bersih(b) for a, b in k.items() if a in r})
    r['doi'] = rapikan_doi(r['doi'])
    r['sumber'] = re.sub(r'\s*\(including subseries.*', '', r['sumber'], flags=re.I)
    m = re.search(r'(?:18|19|20)\d{2}', r['tahun'])
    r['tahun'] = m[0] if m else ''
    m = re.match(r'\d+', r['kutipan'])
    r['kutipan'] = m[0] if m else ''
    b = r['bahasa'].lower()
    r['bahasa'] = '; '.join(BAHASA.get(x.strip(), x.strip()) for x in b.split(';') if x.strip())
    return r


def daftar(s, pemisah=';'):
    return '; '.join(x for x in (bersih(y) for y in (s or '').split(pemisah)) if x)


def dari_csv(teks, asal):
    pemisah = max(',;\t', key=teks.split('\n', 1)[0].count)
    baris = list(csv.DictReader(io.StringIO(teks), delimiter=pemisah))
    if not baris:
        return [], asal
    kepala = [k for k in baris[0] if k]
    if {'judul', 'asal', 'referensi'} <= set(kepala):           # keluaran perintah cari
        return [{k: b.get(k) or '' for k in KOLOM} for b in baris], baris[0]['asal'] or asal
    kecil = {k.lower().strip().strip('"'): k for k in kepala}
    peta = {f: next((kecil[a] for a in al if a in kecil), None) for f, al in ALIAS.items()}
    if peta['kata_indeks'] and peta['kata_indeks'].lower() == 'id' and not {'de', 'cr', 'au'} & set(kecil):
        peta['kata_indeks'] = None              # kolom 'id' biasa, bukan Keywords Plus
    if not peta['judul']:
        raise ValueError('kolom judul tidak dikenali. Kolom yang ada: ' + ', '.join(kepala[:12]))
    if 'eid' in kecil:
        asal = 'Scopus'
    elif 'cites' in kecil and 'gsrank' in kecil:
        asal = 'Publish or Perish'
    hasil = []
    for b in baris:
        v = {f: (b.get(k) or '') if k else '' for f, k in peta.items()}
        pis = ';' if ';' in v['penulis'] or asal == 'Scopus' else ','
        # "Smith, J., Lee, K." tidak bisa dipisah dengan koma saja
        if pis == ',' and re.search(r',\s*(?:[A-Z]\.\s?)+(?:,|$)', v['penulis']):
            orang = re.findall(r'[^,]+,\s*(?:[A-Z]\.[\s-]?)+', v['penulis'])
        else:
            orang = v['penulis'].split(pis)
        v['penulis'] = '; '.join(filter(None, map(nama, orang)))
        v['negara'] = '; '.join(negara_dari(bersih(v['afiliasi'])))
        for f in ('kata_kunci', 'kata_indeks'):
            v[f] = daftar(v[f], ';' if ';' in v[f] or asal == 'Scopus' else ',')
        v['referensi'] = PISAH_REF.join(pecah_referensi(bersih(v['referensi'])))
        hasil.append(rekaman(asal=asal, **v))
    return hasil, asal


def dari_wos(teks):
    hasil, r, tag = [], {}, ''
    for b in teks.splitlines():
        if b[:2] == 'ER':
            if r.get('TI'):
                g = lambda t: ' '.join(r.get(t, []))
                hasil.append(rekaman(
                    asal='Web of Science', judul=g('TI'), penulis='; '.join(map(nama, r.get('AU', []))),
                    tahun=g('PY') or g('EA'), sumber=g('SO'), jenis=g('DT'), bahasa=g('LA'), doi=g('DI'),
                    kutipan=g('TC') or g('Z9'), abstrak=g('AB'), kata_kunci=daftar(g('DE')),
                    kata_indeks=daftar(g('ID')),
                    negara='; '.join(negara_dari('; '.join(x.rstrip('.') for x in r.get('C1', [])))),
                    afiliasi='; '.join(re.sub(r'\[[^\]]*\]\s*', '', x).rstrip('.') for x in r.get('C1', [])),
                    referensi=PISAH_REF.join(r.get('CR', []))))
            r, tag = {}, ''
        elif re.match(r'^[A-Z][A-Z0-9] ', b):
            tag = b[:2]
            r.setdefault(tag, []).append(b[3:].strip())
        elif b.startswith('   ') and tag:
            r[tag].append(b.strip())
    return hasil


def dari_bertanda(teks, nbib=False):
    """RIS, atau .nbib dari PubMed."""
    pola = re.compile(r'^([A-Z]{2,4})\s*- (.*)$' if nbib else r'^([A-Z][A-Z0-9])  ?- ?(.*)$')
    hasil, r, tag = [], {}, ''

    def simpan():
        g = lambda *t: next((r[x] for x in t if r.get(x)), [])
        satu = lambda *t: (g(*t) or [''])[0]
        if not g('TI', 'T1', 'CT'):
            return
        if nbib:
            doi = next((x for x in r.get('LID', []) + r.get('AID', []) if '[doi]' in x), '')
            hasil.append(rekaman(asal='PubMed', judul=satu('TI'), penulis='; '.join(map(nama, g('FAU', 'AU'))),
                                 tahun=satu('DP'), sumber=satu('JT', 'TA'), jenis=satu('PT'), bahasa=satu('LA'),
                                 doi=doi, abstrak=satu('AB'), kata_kunci='; '.join(r.get('OT', [])),
                                 kata_indeks='; '.join(x.replace('*', '').split('/')[0] for x in r.get('MH', [])),
                                 negara='; '.join(negara_dari('; '.join(
                                     re.sub(r'\.?\s*(Electronic address:.*)?$', '', x) for x in r.get('AD', []))))))
        else:
            hasil.append(rekaman(asal=satu('DB', 'DP') or 'RIS', judul=satu('TI', 'T1', 'CT'),
                                 penulis='; '.join(map(nama, g('AU', 'A1'))), tahun=satu('PY', 'Y1', 'DA'),
                                 sumber=satu('T2', 'JO', 'JF', 'BT', 'JA'), jenis=satu('TY'), bahasa=satu('LA'),
                                 doi=satu('DO') or rapikan_doi(satu('UR')), abstrak=satu('AB', 'N2'),
                                 kata_kunci='; '.join(r.get('KW', [])), url=satu('UR')))
    for b in teks.splitlines():
        m = pola.match(b)
        if m and (m[1] == 'ER' or (nbib and m[1] == 'PMID')):
            simpan()
            r, tag = {}, ''
        elif m:
            tag = m[1]
            r.setdefault(tag, []).append(m[2].strip())
        elif b.strip() and tag:
            r[tag][-1] += ' ' + b.strip()
    simpan()
    return hasil


def dari_bib(teks, asal):
    hasil = []
    for m in re.finditer(r'@(\w+)\s*\{', teks):
        if m[1].lower() in ('comment', 'string', 'preamble'):
            continue
        i, dalam = m.end(), 1
        while i < len(teks) and dalam:
            dalam += {'{': 1, '}': -1}.get(teks[i], 0)
            i += 1
        isi, f, j = teks[m.end():i - 1], {}, 0
        while True:
            k = re.compile(r'[,\s]([A-Za-z_-]+)\s*=\s*').search(isi, j)
            if not k:
                break
            j, d, awal = k.end(), 0, k.end()
            kutip = isi[j:j + 1] == '"'
            while j < len(isi):
                d += {'{': 1, '}': -1}.get(isi[j], 0)
                if d == 0 and j > awal and (isi[j] == '"' if kutip else isi[j] == ','):
                    break
                j += 1
            f[k[1].lower()] = re.sub(r'[{}"]', '', isi[awal:j]).strip()
        g = lambda *t: next((f[x] for x in t if f.get(x)), '')
        if not g('title'):
            continue
        kk = g('author_keywords', 'keywords')
        hasil.append(rekaman(asal=g('source') or asal, judul=g('title'), tahun=g('year', 'date'), jenis=m[1],
                             penulis='; '.join(map(nama, re.split(r'\s+and\s+', g('author')))),
                             sumber=g('journal', 'journaltitle', 'booktitle'), doi=g('doi'), abstrak=g('abstract'),
                             kata_kunci=daftar(kk, ';' if ';' in kk else ','), bahasa=g('language'), url=g('url'),
                             kutipan=(re.search(r'cited by:?\s*(\d+)', g('note'), re.I) or [0, ''])[1]))
    return hasil


def baca_berkas(path):
    """(rekaman, nama basis data)"""
    teks, asal = baca_teks(path), os.path.splitext(os.path.basename(path))[0]
    akhir = path.lower().rsplit('.', 1)[-1]
    if akhir == 'bib':
        h = dari_bib(teks, asal)
    elif akhir == 'nbib' or teks.lstrip().startswith('PMID-'):
        h = dari_bertanda(teks, nbib=True)
    elif teks.startswith('FN ') or re.search(r'^PT [A-Z]\s*$', teks[:400], re.M):
        h = dari_wos(teks)
    elif akhir == 'ris' or re.search(r'^TY  ?-', teks[:400], re.M):
        h = dari_bertanda(teks)
    else:
        h, asal = dari_csv(teks, asal)
    if not h:
        raise ValueError('tidak ada rekaman yang terbaca')
    return h, h[0]['asal'] or asal


# ---------- duplikat ----------
def terbitan_awal(r):
    s = (r['doi'] + ' ' + r['sumber'] + ' ' + r['jenis']).lower()
    return any(x in s for x in ('arxiv', 'preprint', 'ssrn', 'biorxiv', 'medrxiv', 'research square', '/rs.'))


def buang_duplikat(rek):
    """(rekaman unik, log duplikat, pasangan yang perlu dicek orang)"""
    unik, doi, judul, log, cek = [], {}, {}, [], []
    # rekaman terlengkap menjadi induk
    urut = sorted(rek, key=lambda r: (terbitan_awal(r), not r['referensi'], not r['abstrak'], not r['doi']))
    for r in urut:
        k, induk, sebab = kunci(r['judul']), None, ''
        if r['doi'] and r['doi'] in doi:
            induk, sebab = doi[r['doi']], 'DOI sama'
        else:
            for c in judul.get(k, []):
                th = abs(int(r['tahun'] or 0) - int(c['tahun'] or 0)) if r['tahun'] and c['tahun'] else 0
                p1, p2 = [kunci(x['penulis'].split(';')[0].rsplit(' ', 1)[0]) for x in (r, c)]
                beda_doi = r['doi'] and c['doi']
                penulis_cocok = not p1 or not p2 or p1 in p2 or p2 in p1
                if beda_doi and not terbitan_awal(r) and not terbitan_awal(c) or th > 2 or len(k) < 25 \
                        or not penulis_cocok:
                    cek.append((r, c, 'judul sama, tetapi DOI, tahun, atau penulis berbeda'))
                else:
                    induk, sebab = c, 'judul sama' + (', satu versi pracetak' if beda_doi else '')
                    break
        if induk is None:
            unik.append(r)
            judul.setdefault(k, []).append(r)
            if r['doi']:
                doi[r['doi']] = r
            continue
        log.append((r, induk, sebab))
        if r['doi']:
            doi.setdefault(r['doi'], induk)
        for f in KOLOM:
            if not induk[f] and r[f]:
                induk[f] = r[f]
        for a in r['asal'].split('; '):
            if a not in induk['asal'].split('; '):
                induk['asal'] += '; ' + a
    return unik, log, cek


def mirip(unik):
    """Pasangan dengan penulis pertama sama dan judul hampir sama, untuk diperiksa orang."""
    blok, cek = {}, []
    for r in unik:
        blok.setdefault(kunci(r['penulis'].split(';')[0].rsplit(' ', 1)[0]), []).append(r)
    for nm, g in blok.items():
        for i, r in enumerate(g if nm else []):
            for c in g[:i]:
                a, b = kunci(r['judul']), kunci(c['judul'])
                if a == b or abs(int(r['tahun'] or 0) - int(c['tahun'] or 0)) > 2 and r['tahun'] and c['tahun']:
                    continue
                m = difflib.SequenceMatcher(None, a, b, autojunk=False)
                if min(len(a), len(b)) > 30 and (a in b or b in a) or m.quick_ratio() > .8 and m.ratio() > .8:
                    cek.append((r, c, 'judul hampir sama, penulis pertama sama'))
    return cek


def beri_id(rek, lama):
    """Id tetap sama walau korpus digabung ulang, supaya keputusan penyaringan tidak hilang."""
    d1 = {r['doi']: r['id'] for r in lama if r['doi']}
    d2 = {(kunci(r['judul']), r['tahun']): r['id'] for r in lama}
    pakai = set()
    for r in rek:
        i = d1.get(r['doi']) if r['doi'] else None
        i = i or d2.get((kunci(r['judul']), r['tahun']))
        if not i or i in pakai:
            h = hashlib.sha1((r['doi'] + kunci(r['judul']) + r['tahun']).encode()).hexdigest()
            i = next(x for x in ('A' + h[j:j + 6] for j in range(34)) if x not in pakai and x not in d1.values())
        pakai.add(i)
        r['id'] = i
    return rek


# ---------- OpenAlex ----------
def ambil(param):
    if os.environ.get('OPENALEX_API_KEY'):
        param = {**param, 'api_key': os.environ['OPENALEX_API_KEY']}
    url = 'https://api.openalex.org/works?' + urllib.parse.urlencode(param)
    sebab = ''
    for i in range(4):
        try:
            q = urllib.request.Request(url, headers={'User-Agent': 'slr-bibliometrik/0.2'})
            with urllib.request.urlopen(q, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            isi = e.read().decode('utf-8', 'replace')[:300]
            if e.code == 429:
                sebab = 'batas harian atau kecepatan OpenAlex tercapai (HTTP 429). Pasang OPENALEX_API_KEY gratis.'
            elif e.code in (403, 407):
                raise LayananGagal('JARINGAN DITUTUP: ' + isi[:120])
            elif e.code < 500:
                raise LayananGagal(f'OpenAlex menolak permintaan (HTTP {e.code}): {isi}')
            else:
                sebab = f'HTTP {e.code}'
        except (OSError, json.JSONDecodeError) as e:
            sebab = str(e)
            if 'Tunnel connection failed' in sebab or 'resolution' in sebab or 'not known' in sebab:
                raise LayananGagal('JARINGAN DITUTUP: ' + sebab)
        time.sleep(2 * (i + 1))
    raise LayananGagal(sebab)


PILIH = ('id,doi,title,publication_year,type,language,cited_by_count,is_retracted,primary_location,best_oa_location,authorships,'
         'keywords,referenced_works,abstract_inverted_index')


def dari_openalex(w):
    kata = sorted((p, k) for k, ps in (w.get('abstract_inverted_index') or {}).items() for p in ps)
    lok = w.get('primary_location') or {}
    neg, afl = [], []
    for a in w.get('authorships') or []:
        neg += [NEGARA.get(c, c) for c in a.get('countries') or []]
        afl += [f"{(x.get('display_name') or '').replace(',', '').replace(';', '')}, "
                f"{NEGARA.get(x.get('country_code'), x.get('country_code') or '')}" for x in a.get('institutions') or []]
    i = lambda u: (u or '').rsplit('/', 1)[-1]
    return rekaman(
        judul=w.get('title'), tahun=w.get('publication_year'), doi=w.get('doi'), jenis=w.get('type'),
        penulis='; '.join(nama(a['author'].get('display_name') or '') for a in w.get('authorships') or []),
        sumber=(lok.get('source') or {}).get('display_name'), bahasa=w.get('language'),
        kutipan=w.get('cited_by_count'), abstrak=' '.join(k for _, k in kata),
        kata_indeks='; '.join(k['display_name'] for k in w.get('keywords') or []),
        negara='; '.join(dict.fromkeys(neg)), afiliasi='; '.join(dict.fromkeys(afl)), id_openalex=i(w['id']), url=w['id'],
        ref_openalex=PISAH_REF.join(map(i, w.get('referenced_works') or [])),
        pdf=(w.get('best_oa_location') or {}).get('pdf_url'),
        ditarik='ya' if w.get('is_retracted') else '', asal='OpenAlex')


def cari_openalex(kueri, dari, sampai, maks):
    """(rekaman, jumlah total). Total bisa lebih besar daripada rekaman bila maks tercapai."""
    # koma memisahkan filter di OpenAlex
    p = {'filter': f"title_and_abstract.search:{kueri.replace(',', ' ')},publication_year:{dari}-{sampai}",
         'select': PILIH, 'per-page': 200, 'sort': 'publication_date:desc,cited_by_count:desc', 'page': 1}
    hasil, total = {}, None
    while total is None or (p['page'] - 1) * 200 < total:      # paging biasa: sampai 10.000 tanpa kunci
        d = ambil(p)
        total = d['meta']['count']
        if total > maks:
            return [], total
        hasil.update({w['id']: dari_openalex(w) for w in d['results'] if w.get('title')})
        p['page'] += 1
    return list(hasil.values()), total


def lengkapi_openalex(rek):
    """Mengisi referensi versi OpenAlex lewat DOI, supaya korpus campuran memakai satu bentuk referensi."""
    perlu = {r['doi']: r for r in rek if r['doi'] and not r['id_openalex'] and not re.search(r'[,|]', r['doi'])}
    ketemu, d = 0, list(perlu)
    for i in range(0, len(d), 40):
        for w in ambil({'filter': 'doi:' + '|'.join(d[i:i + 40]), 'select': PILIH, 'per-page': 100})['results']:
            o = dari_openalex(w)
            r = perlu.get(o['doi'])
            if not r or r['id_openalex']:
                continue
            ketemu += 1
            for f in ('ref_openalex', 'id_openalex', 'ditarik', 'pdf'):
                r[f] = o[f]
            for f in ('abstrak', 'negara', 'afiliasi', 'kutipan', 'penulis', 'tahun', 'bahasa'):
                r[f] = r[f] or o[f]
    return ketemu, len(d)


def label_openalex(ids):
    """{id: 'PENULIS, TAHUN, JUDUL'} untuk referensi OpenAlex."""
    h = {}
    for i in range(0, len(ids), 80):
        for w in ambil({'filter': 'openalex:' + '|'.join(ids[i:i + 80]), 'per-page': 100,
                        'select': 'id,title,publication_year,authorships'})['results']:
            a = w.get('authorships') or [{'author': {'display_name': 'Anonim'}}]
            h[w['id'].rsplit('/', 1)[-1]] = (f"{nama(a[0]['author'].get('display_name') or 'Anonim')}, "
                                             f"{w.get('publication_year')}, {bersih(w.get('title'))[:80].replace(',', '')}")
    return h


def jumlah_openalex(kueri, dari, sampai):
    return ambil({'filter': f"title_and_abstract.search:{kueri.replace(',', ' ')},publication_year:{dari}-{sampai}",
                  'per-page': 1, 'select': 'id'})['meta']['count']


def bola_salju(inti, rujukan, saringan, dari, sampai, maks=2000):
    """Satu putaran: yang dirujuk (rujukan) dan yang merujuk (inti). Saringan menjaga hasilnya tetap di dalam bidang."""
    h, s = {}, f"title_and_abstract.search:{saringan.replace(',', ' ')},publication_year:{dari}-{sampai}"
    for medan, ids in (('openalex', sorted(rujukan)), ('cites', sorted(inti))):
        for i in range(0, len(ids), 80):
            hal, total = 1, None
            while total is None or (hal - 1) * 200 < min(total, maks):
                d = ambil({'filter': f"{medan}:{'|'.join(ids[i:i + 80])},{s}", 'select': PILIH, 'per-page': 200, 'page': hal})
                total, hal = d['meta']['count'], hal + 1
                for w in d['results']:
                    if w.get('title'):
                        h.setdefault(w['id'], dari_openalex(w))
    return list(h.values())


def rujukan_doi(dois):
    h = []
    for i in range(0, len(dois), 40):
        h += [dari_openalex(w) for w in ambil({'filter': 'doi:' + '|'.join(dois[i:i + 40]), 'select': PILIH,
                                               'per-page': 100})['results']]
    return h


def teks_pmc(dois):
    """{doi: teks penuh} dari koleksi akses terbuka PubMed Central, lewat nomor PMC yang dicatat OpenAlex."""
    h, dois = {}, list(dois)
    for i in range(0, len(dois), 40):
        d = ambil({'filter': 'doi:' + '|'.join(dois[i:i + 40]), 'per-page': 50, 'select': 'doi,ids'})
        for w in d.get('results', []):
            m = re.search(r'(\d+)/?$', (w.get('ids') or {}).get('pmcid') or '')
            if not m:
                continue
            dasar = 'https://pmc-oa-opendata.s3.amazonaws.com/'
            try:
                k = re.findall(r'<Key>([^<]+\.txt)</Key>', unduh(f'{dasar}?list-type=2&prefix=PMC{m[1]}.').decode())
                if k:
                    h[rapikan_doi(w['doi'])] = unduh(dasar + sorted(k)[-1]).decode('utf-8', 'replace')
            except (OSError, ValueError):
                pass
    return h


def unduh(url, maks=60_000_000):
    q = urllib.request.Request(url, headers={'User-Agent': 'slr-bibliometrik/0.2'})
    with urllib.request.urlopen(q, timeout=40) as r:
        b = r.read(maks + 1)
    if len(b) > maks:
        raise ValueError('berkas terlalu besar')
    return b

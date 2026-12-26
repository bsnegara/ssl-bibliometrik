"""Tulis dan baca .xlsx sederhana tanpa pustaka tambahan. Excel berbahasa Indonesia sering salah
memisah kolom CSV, jadi berkas yang diisi orang dibuat sebagai .xlsx."""
import re, zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
TERLARANG = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]')


def kolom(i):
    s = ''
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def tulis(path, lembar):
    """lembar: [(nama, kepala, baris, {kolom: lebar}, {kolom: [pilihan]})]"""
    isi = {}
    for n, (nm, kepala, baris, lebar, pilihan) in enumerate(lembar, 1):
        x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="%s"><sheetViews><sheetView '
             'workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
             '</sheetView></sheetViews><cols>' % NS['m']]
        x += [f'<col min="{i}" max="{i}" width="{lebar.get(k, 14)}" customWidth="1"/>' for i, k in enumerate(kepala, 1)]
        x.append('</cols><sheetData>')
        for r, b in enumerate([kepala] + baris, 1):
            x.append(f'<row r="{r}">')
            for c, v in enumerate(b):
                if v in ('', None):
                    if r > 1:
                        x.append(f'<c r="{kolom(c)}{r}" s="2"/>')
                elif isinstance(v, (int, float)):
                    x.append(f'<c r="{kolom(c)}{r}" s="2"><v>{v}</v></c>')
                else:
                    t = escape(TERLARANG.sub('', str(v))[:32000])
                    x.append(f'<c r="{kolom(c)}{r}" t="inlineStr" s="{1 if r == 1 else 2}"><is>'
                             f'<t xml:space="preserve">{t}</t></is></c>')
            x.append('</row>')
        x.append('</sheetData>')
        if baris:
            x.append(f'<autoFilter ref="A1:{kolom(len(kepala) - 1)}{len(baris) + 1}"/>')
        pil = [(kepala.index(k), v) for k, v in pilihan.items() if k in kepala]
        if pil and baris:
            x.append(f'<dataValidations count="{len(pil)}">')
            for c, v in pil:
                x.append(f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" sqref="{kolom(c)}2:'
                         f'{kolom(c)}{len(baris) + 1}"><formula1>"{",".join(v)}"</formula1></dataValidation>')
            x.append('</dataValidations>')
        x.append('</worksheet>')
        isi[f'xl/worksheets/sheet{n}.xml'] = ''.join(x)
    n = len(lembar)
    kep = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    ct = 'application/vnd.openxmlformats-officedocument.spreadsheetml.'
    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    paket = 'http://schemas.openxmlformats.org/package/2006/'
    isi['[Content_Types].xml'] = (
        f'{kep}<Types xmlns="{paket}content-types"><Default Extension="rels" ContentType="application/vnd.'
        f'openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="/xl/workbook.xml" ContentType="{ct}sheet.main+xml"/><Override PartName="/xl/styles.xml" '
        f'ContentType="{ct}styles+xml"/>' + ''.join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{ct}worksheet+xml"/>'
            for i in range(1, n + 1)) + '</Types>')
    isi['_rels/.rels'] = (f'{kep}<Relationships xmlns="{paket}relationships"><Relationship Id="rId1" '
                          f'Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    isi['xl/workbook.xml'] = (f'{kep}<workbook xmlns="{NS["m"]}" xmlns:r="{rel}"><sheets>' + ''.join(
        f'<sheet name="{escape(l[0])}" sheetId="{i}" r:id="rId{i}"/>' for i, l in enumerate(lembar, 1)) +
        '</sheets></workbook>')
    isi['xl/_rels/workbook.xml.rels'] = (f'{kep}<Relationships xmlns="{paket}relationships">' + ''.join(
        f'<Relationship Id="rId{i}" Type="{rel}/worksheet" Target="worksheets/sheet{i}.xml"/>'
        for i in range(1, n + 1)) + f'<Relationship Id="rId{n + 1}" Type="{rel}/styles" Target="styles.xml"/>'
        '</Relationships>')
    isi['xl/styles.xml'] = (
        f'{kep}<styleSheet xmlns="{NS["m"]}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/>'
        '<sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/>'
        '</fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor '
        'rgb="FFE8EEF7"/></patternFill></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1">'
        '<xf/></cellStyleXfs><cellXfs count="3"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1"/>'
        '<xf applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs></styleSheet>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for k in ['[Content_Types].xml'] + [k for k in isi if k != '[Content_Types].xml']:
            z.writestr(k, isi[k])


def baca(path):
    """Lembar pertama sebagai daftar dict. Bisa membaca hasil simpan ulang dari Excel dan Google Sheets."""
    with zipfile.ZipFile(path) as z:
        bersama = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
                bersama.append(''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])))
        wb = ET.fromstring(z.read('xl/workbook.xml'))
        rid = wb.find('m:sheets/m:sheet', NS).get(
            '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        tujuan = next(r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
                      if r.get('Id') == rid)
        akar = ET.fromstring(z.read(tujuan.lstrip('/') if tujuan.startswith('/') else 'xl/' + tujuan))
    baris = []
    for r in akar.find('m:sheetData', NS):
        b = {}
        for i, c in enumerate(r):
            a = re.match(r'[A-Z]+', c.get('r') or kolom(i))[0]
            v = c.find('m:v', NS)
            if c.get('t') == 'inlineStr':
                b[a] = ''.join(t.text or '' for t in c.iter('{%s}t' % NS['m']))
            elif v is not None and v.text is not None:
                b[a] = bersama[int(v.text)] if c.get('t') == 's' else re.sub(r'\.0$', '', v.text)
        baris.append(b)
    if not baris:
        return []
    kepala = baris[0]
    return [{n: b.get(a, '').strip() for a, n in kepala.items()} for b in baris[1:] if any(b.values())]

"""Menyusun naskah: token angka diisi dari data, sitasi diperiksa ke korpus, lalu ditulis sebagai .docx."""
import os, re, shutil, struct, subprocess, tempfile, zipfile
from xml.sax.saxutils import escape

TOKEN = re.compile(r'\{\{\s*([\w.]+)\s*\}\}')
SITASI = re.compile(r'\[((?:@A[0-9a-f]{6})(?:\s*;\s*@A[0-9a-f]{6})*)\]')
ANGKA = re.compile(r'(?<![\w@.])(?<![A-Za-z]-)\d+(?:[.,]\d+)*%?(?![\w])')


def isi_token(teks, nilai):
    luput = []

    def g(m):
        v = nilai.get(m[1])
        if v is None or v == '':
            luput.append(m[1])
            return f'[ANGKA BELUM ADA: {m[1]}]'
        return str(v)
    return TOKEN.sub(g, teks), sorted(set(luput))


def sebut(r, dan):
    p = [x.rsplit(' ', 1)[0] for x in r['penulis'].split('; ') if x] or [r['judul'][:30]]
    n = p[0] if len(p) == 1 else f'{p[0]} {dan} {p[1]}' if len(p) == 2 else f'{p[0]} et al.'
    return n


def tanda_tahun(rek):
    """2023a dan 2023b bila penulis dan tahunnya sama."""
    kel, h = {}, {}
    for r in sorted(rek, key=lambda r: r['judul']):
        kel.setdefault((sebut(r, '&'), r['tahun']), []).append(r)
    for (_, t), g in kel.items():
        for i, r in enumerate(g):
            h[r['id']] = (t or 't.t.') + (chr(97 + i) if len(g) > 1 else '')
    return h


def pustaka(r, th):
    p = []
    for x in r['penulis'].split('; '):
        a, _, i = x.rpartition(' ')
        p.append(f"{a}, {' '.join(c + '.' for c in i)}" if a and i.isupper() and len(i) < 6 else x)
    if len(p) > 20:
        p = p[:19] + ['…', p[-1]]
    n = p[0] if len(p) == 1 else ', '.join(p[:-1]) + ', & ' + p[-1]
    jurnal = f" *{r['sumber']}*." if r['sumber'] else ''
    return (f"{n} ({th}). {r['judul'].rstrip('.')}.{jurnal}"
            + (f" https://doi.org/{r['doi']}" if r['doi'] else f" {r['url']}" if r['url'] else ''))


def bibtex(r):
    a = ' and '.join(re.sub(r'^(.*) ([A-Z]+)$', lambda m: f"{m[1]}, {' '.join(c + '.' for c in m[2])}", x)
                     for x in r['penulis'].split('; '))
    s = lambda x: re.sub(r'([&%$#_])', r'\\\1', x)
    b = [('author', a), ('title', '{' + s(r['judul']) + '}'), ('journal', s(r['sumber'])), ('year', r['tahun']),
         ('doi', r['doi'])]
    return f"@article{{{r['id']},\n" + ',\n'.join(f'  {k} = {{{v}}}' for k, v in b if v) + '\n}\n'


def periksa_angka(teks_asli, korpus, ekstraksi):
    """Angka yang diketik langsung di kalimat. Aman bila kalimatnya menyitasi dokumen yang memuat angka itu."""
    h = []
    for brs in re.sub(r'\[TULIS[^\]]*\]', '', teks_asli).splitlines():
        if brs.startswith(('#', '|', '!', '>', '<!--')) or not brs.strip():
            continue
        for k in re.split(r'(?<=[.!?])\s+(?=[A-Z\[])', brs):
            if '[TULIS' in k or ' TULIS:' in k:
                continue
            ids = re.findall(r'@(A[0-9a-f]{6})', k)
            bukti = ' '.join(korpus[i]['judul'] + ' ' + korpus[i]['abstrak'] + ' ' + ' '.join(
                str(v) for v in ekstraksi.get(i, {}).values()) for i in ids if i in korpus)
            polos = TOKEN.sub('', SITASI.sub('', k))
            polos = re.sub(r'\b(?:Gambar|Tabel|Figure|Table|PP|RQ|Bagian|Section|PRISMA|Klaster|Cluster)\s*\d+', '', polos)
            ada = {x.strip('%').replace(',', '.') for x in ANGKA.findall(bukti)}
            for a in ANGKA.findall(polos):
                if a.strip('%').replace(',', '.') not in ada:
                    h.append((a, k.strip()[:140]))
    return h


# ---------- gambar ----------
def ke_png(svg):
    """PNG dari SVG memakai alat yang tersedia; None bila tidak ada."""
    keluar = os.path.join(tempfile.gettempdir(), f'slr-{os.getpid()}-{abs(hash(svg))}.png')
    try:
        import cairosvg
        cairosvg.svg2png(url=svg, write_to=keluar, scale=2)
        return keluar
    except Exception:
        pass
    for alat, arg in (('rsvg-convert', ['-z', '2', '-o', keluar, svg]),
                      ('inkscape', [svg, '-d', '192', '-o', keluar]), ('magick', ['-density', '192', svg, keluar]),
                      ('convert', ['-density', '192', svg, keluar])):
        if shutil.which(alat):
            try:
                subprocess.run([alat] + arg, check=True, capture_output=True, timeout=60)
                if os.path.exists(keluar):
                    return keluar
            except (subprocess.SubprocessError, OSError):
                pass
    if shutil.which('soffice'):
        d = tempfile.mkdtemp()
        try:
            subprocess.run(['soffice', '--headless', '--convert-to', 'png:draw_png_Export:{"PixelWidth":{"type":"long",'
                            '"value":"1500"}}', '--outdir', d, svg], check=True, capture_output=True, timeout=90)
            f = os.path.join(d, os.path.splitext(os.path.basename(svg))[0] + '.png')
            return f if os.path.exists(f) else None
        except (subprocess.SubprocessError, OSError):
            pass
    return None


# ---------- docx ----------
def _lari(s):
    h = []
    for p in re.split(r'(\*\*.+?\*\*|\*[^*\s][^*]*?\*)', s):
        if not p:
            continue
        g = ''
        if p.startswith('**') and p.endswith('**') and len(p) > 4:
            p, g = p[2:-2], '<w:rPr><w:b/></w:rPr>'
        elif p.startswith('*') and p.endswith('*') and len(p) > 2:
            p, g = p[1:-1], '<w:rPr><w:i/></w:rPr>'
        h.append(f'<w:r>{g}<w:t xml:space="preserve">{escape(p)}</w:t></w:r>')
    return ''.join(h)


def _par(s, gaya='', lain=''):
    g = f'<w:pStyle w:val="{gaya}"/>' if gaya else ''
    return f'<w:p><w:pPr>{g}{lain}</w:pPr>{_lari(s)}</w:p>'


def docx(md, path, akar):
    """Markdown sederhana (judul, paragraf, daftar, tabel, gambar) menjadi .docx. Mengembalikan gambar yang gagal."""
    badan, media, gagal, i = [], [], [], 0
    b = md.splitlines()
    while i < len(b):
        s = b[i].rstrip()
        m = re.match(r'(#{1,4}) (.+)', s)
        g = re.match(r'!\[(.*)\]\((.+)\)', s)
        if not s or s.startswith('<!--'):
            pass
        elif m:
            badan.append(_par(m[2], 'Title' if len(m[1]) == 1 else f'Heading{len(m[1]) - 1}'))
        elif g:
            f = os.path.join(akar, g[2])
            png = ke_png(f) if f.endswith('.svg') and os.path.exists(f) else f if os.path.exists(f) else None
            if png:
                l, t = struct.unpack('>II', open(png, 'rb').read(24)[16:24])
                cx = 5486400
                cy = int(cx * t / l)
                if cy > 7000000:
                    cx, cy = int(cx * 7000000 / cy), 7000000
                media.append(png)
                n = len(media)
                badan.append(
                    '<w:p><w:pPr><w:keepNext/><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline><wp:extent '
                    f'cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="Gambar {n}" descr="{escape(g[1], {chr(34): "&quot;"})}"/>'
                    '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
                    f'<pic:nvPicPr><pic:cNvPr id="{n}" name="gambar{n}.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill>'
                    f'<a:blip r:embed="rImg{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm>'
                    f'<a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/>'
                    '</a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
            else:
                gagal.append(g[2])
                badan.append(_par(f'[Sisipkan gambar: {g[2]}]'))
            badan.append(_par(g[1], 'Caption'))
        elif s.startswith('|'):
            t = []
            while i < len(b) and b[i].startswith('|'):
                sel = [x.strip() for x in re.split(r'(?<!\\)\|', b[i].strip().strip('|'))]
                if not all(re.fullmatch(r':?-+:?', x) for x in sel):
                    t.append(sel)
                i += 1
            i -= 1
            tepi = ''.join(f'<w:{x} w:val="single" w:sz="4" w:color="BBBBBB"/>' for x in ('top', 'bottom', 'insideH'))
            badan.append(f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{tepi}</w:tblBorders></w:tblPr>'
                         + '<w:tblGrid>' + '<w:gridCol/>' * len(t[0]) + '</w:tblGrid>'
                         + ''.join('<w:tr>' + ('<w:trPr><w:tblHeader/></w:trPr>' if n == 0 else '') + ''.join(
                             f'<w:tc><w:tcPr/>{_par(f"**{x}**" if n == 0 and x else x, "Tabel")}</w:tc>'
                             for x in (r + [''] * len(t[0]))[:len(t[0])]) + '</w:tr>' for n, r in enumerate(t))
                         + '</w:tbl><w:p/>')
        elif s.startswith('> '):
            badan.append(_par(s[2:], 'Peringatan'))
        elif re.match(r'[-*] ', s):
            badan.append(_par('•\t' + s[2:], '', '<w:tabs><w:tab w:val="left" w:pos="360"/></w:tabs><w:ind w:left="360" '
                              'w:hanging="360"/>'))
        elif re.match(r'\d+\. ', s):
            badan.append(_par(s, '', '<w:ind w:left="360" w:hanging="360"/>'))
        else:
            badan.append(_par(s, 'Pustaka' if b[max(0, i - 1)].startswith('<!--p') else ''))
        i += 1
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    P = 'http://schemas.openxmlformats.org/package/2006/'
    kep = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    dok = (f'{kep}<w:document xmlns:w="{W}" xmlns:r="{R}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/'
           'wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://'
           f'schemas.openxmlformats.org/drawingml/2006/picture"><w:body>{"".join(badan)}<w:sectPr><w:pgSz w:w="11906" '
           'w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" '
           'w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')

    def gy(i, n, ppr='', rpr='', dasar='Normal'):
        return (f'<w:style w:type="paragraph" w:styleId="{i}"><w:name w:val="{n}"/>'
                + (f'<w:basedOn w:val="{dasar}"/>' if i != 'Normal' else '')
                + f'<w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')
    uk = lambda n: f'<w:sz w:val="{n}"/>'
    jd = lambda a, k: f'<w:keepNext/><w:spacing w:before="{a}" w:after="80"/><w:outlineLvl w:val="{k}"/>'
    gaya = (f'{kep}<w:styles xmlns:w="{W}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" '
            'w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/></w:rPr></w:rPrDefault></w:docDefaults>'
            + gy('Normal', 'Normal', '<w:spacing w:after="120" w:line="300" w:lineRule="auto"/>')
            + gy('Title', 'Title', '<w:spacing w:after="240"/><w:jc w:val="center"/>', '<w:b/>' + uk(32))
            + gy('Heading1', 'heading 1', jd(320, 0), '<w:b/>' + uk(28))
            + gy('Heading2', 'heading 2', jd(240, 1), '<w:b/>' + uk(25))
            + gy('Heading3', 'heading 3', jd(200, 2), '<w:b/><w:i/>')
            + gy('Caption', 'caption', '<w:spacing w:after="240"/><w:jc w:val="center"/>', uk(20))
            + gy('Tabel', 'Tabel', '<w:spacing w:before="40" w:after="40" w:line="240" w:lineRule="auto"/>', uk(19))
            + gy('Pustaka', 'Pustaka', '<w:ind w:left="567" w:hanging="567"/>', uk(22))
            + gy('Peringatan', 'Peringatan', '<w:shd w:val="clear" w:fill="FDECEA"/>', '<w:b/><w:color w:val="8A1C1C"/>')
            + '</w:styles>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        ct = 'application/vnd.openxmlformats-officedocument.wordprocessingml.'
        z.writestr('[Content_Types].xml', f'{kep}<Types xmlns="{P}content-types"><Default Extension="rels" ContentType='
                   '"application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType='
                   '"application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/'
                   f'document.xml" ContentType="{ct}document.main+xml"/><Override PartName="/word/styles.xml" '
                   f'ContentType="{ct}styles+xml"/></Types>')
        z.writestr('_rels/.rels', f'{kep}<Relationships xmlns="{P}relationships"><Relationship Id="rId1" Type="{R}/'
                   'officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/_rels/document.xml.rels', f'{kep}<Relationships xmlns="{P}relationships"><Relationship '
                   f'Id="rSt" Type="{R}/styles" Target="styles.xml"/>' + ''.join(
                       f'<Relationship Id="rImg{n}" Type="{R}/image" Target="media/gambar{n}.png"/>'
                       for n in range(1, len(media) + 1)) + '</Relationships>')
        z.writestr('word/document.xml', dok)
        z.writestr('word/styles.xml', gaya)
        for n, f in enumerate(media, 1):
            z.write(f, f'word/media/gambar{n}.png')
    return gagal

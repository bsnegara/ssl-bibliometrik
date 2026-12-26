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


def tulis_bibliometrix(path, rek, ref):
    """Tabel dengan nama kolom bibliometrix. ref: daftar referensi terbaca untuk tiap rekaman."""
    kep = ['AU', 'TI', 'SO', 'JI', 'DT', 'LA', 'DE', 'ID', 'AB', 'C1', 'RP', 'CR', 'TC', 'PY', 'DI', 'UT', 'DB', 'AU_CO', 'AU1_CO']
    with open(path, 'w', newline='', encoding='utf-8') as b:
        w = csv.writer(b)
        w.writerow(kep)
        for r, cr in zip(rek, ref):
            t = lambda k: r[k].replace('; ', ';').upper()
            c1 = t('afiliasi') or ';'.join(f'TIDAK DIKETAHUI, {n.upper()}' for n in r['negara'].split('; ') if n)
            neg = [{'UNITED STATES': 'USA', 'SOUTH KOREA': 'KOREA'}.get(n, n) for n in t('negara').split(';')]
            w.writerow([t('penulis'), r['judul'].upper(), r['sumber'].upper(), r['sumber'].upper(), r['jenis'].upper(),
                        r['bahasa'].upper(), t('kata_kunci'), t('kata_indeks'), r['abstrak'].upper(), c1,
                        c1.split(';')[0], ';'.join(x.replace(';', ',').upper() for x in cr), r['kutipan'] or 0,
                        r['tahun'], r['doi'], r['id'], 'ISI', ';'.join(neg), neg[0]])


R_SKRIP = r'''# Analisis bibliometrix untuk korpus hasil SLR Bibliometrik.
# Jalankan:  Rscript analisis.R        (semua tabel dan gambar masuk ke folder hasil)
#            Rscript analisis.R shiny  (membuka biblioshiny; muat korpus.xlsx lewat menu Data > Load)
arg <- commandArgs(trailingOnly = TRUE)
berkas <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))
if (length(berkas)) setwd(dirname(normalizePath(berkas)))
if (!requireNamespace("bibliometrix", quietly = TRUE)) {
  message("Memasang paket bibliometrix. Ini bisa memakan waktu beberapa menit.")
  install.packages("bibliometrix", repos = "https://cloud.r-project.org")
}
suppressPackageStartupMessages(library(bibliometrix))
if (length(arg) && arg[1] == "shiny") {
  biblioshiny()
  quit(save = "no")
}
dir.create("hasil", showWarnings = FALSE)
set.seed(1)

M <- read.csv("korpus_bibliometrix.csv", encoding = "UTF-8", colClasses = "character", na.strings = "")
M$PY <- as.numeric(M$PY); M$TC <- as.numeric(M$TC)
class(M) <- c("bibliometrixDB", "data.frame")
M <- metaTagExtraction(M, Field = "SR")
row.names(M) <- make.unique(as.character(M$SR))
M$SR <- row.names(M)
M <- metaTagExtraction(M, Field = "AU_UN")
save(M, file = "hasil/M.RData")
if (requireNamespace("openxlsx", quietly = TRUE)) openxlsx::write.xlsx(as.data.frame(M), "korpus.xlsx")

catat <- c()
coba <- function(nama, kode) {
  h <- tryCatch({ force(kode); "OK" }, error = function(e) paste("GAGAL:", conditionMessage(e)))
  catat <<- c(catat, paste(nama, h))
  message(nama, " ", h)
}
gambar <- function(nama, p, l = 9, t = 6) {
  png(file.path("hasil", nama), width = l, height = t, units = "in", res = 200)
  on.exit(dev.off())
  print(p)
}
tabel <- function(x, nama) write.csv(x, file.path("hasil", nama), row.names = FALSE)

H <- biblioAnalysis(M, sep = ";")
coba("ringkasan", {
  S <- summary(H, k = 20, pause = FALSE, verbose = FALSE)
  tabel(S$MainInformationDF, "ringkasan.csv"); tabel(S$AnnualProduction, "tahun.csv")
  tabel(S$MostRelSources, "sumber.csv"); tabel(S$MostProdAuthors, "penulis.csv")
  tabel(S$MostCitedPapers, "sitasi.csv")
})
medan <- if (mean(!is.na(M$DE)) >= .5) "DE" else "ID"
coba("bradford", tabel(bradford(M)$table, "bradford.csv"))
coba("lotka", {
  L <- lotka(M)
  tabel(if (!is.null(L$AuthorProd)) L$AuthorProd else L[[length(L)]], "lotka.csv")
})
coba("peta_tematik", {
  P <- thematicMap(M, field = medan, n = 250, minfreq = max(2, round(1000 * 2 / nrow(M))), stemming = FALSE,
                   size = .5, n.labels = 3, repel = TRUE)
  gambar("peta_tematik.png", P$map); tabel(P$clusters, "peta_tematik.csv")
})
coba("tren_topik", {
  P <- fieldByYear(M, field = medan, min.freq = 3, n.items = 5, graph = FALSE)
  gambar("tren_topik.png", P$graph); tabel(P$df_graph, "tren_topik.csv")
})
coba("ko_sitasi", {
  N <- biblioNetwork(M, analysis = "co-citation", network = "references", sep = ";")
  png("hasil/ko_sitasi.png", width = 9, height = 7, units = "in", res = 200)
  net <- networkPlot(N, n = 30, Title = "Co-citation", type = "fruchterman", size.cex = TRUE, size = 12,
                     remove.multiple = FALSE, labelsize = .6, edgesize = 2, verbose = TRUE)
  dev.off()
  tabel(net$cluster_res, "ko_sitasi.csv")
})
coba("negara", {
  N <- biblioNetwork(M, analysis = "collaboration", network = "countries", sep = ";")
  png("hasil/kolaborasi_negara.png", width = 9, height = 7, units = "in", res = 200)
  net <- networkPlot(N, n = min(30, nrow(N)), Title = "Country collaboration", type = "circle", size = TRUE,
                     remove.multiple = FALSE, labelsize = .7, verbose = TRUE)
  dev.off()
  tabel(net$cluster_res, "kolaborasi_negara.csv")
})
writeLines(c(paste("bibliometrix", packageVersion("bibliometrix")), R.version.string, paste("dokumen", nrow(M)),
             paste("medan kata kunci", medan), catat), "hasil/catatan.txt")
if (any(grepl("GAGAL", catat))) message("Sebagian analisis gagal. Lihat hasil/catatan.txt.")
'''

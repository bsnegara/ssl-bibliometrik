# Analisis bibliometrix lengkap (setara menu biblioshiny) untuk korpus hasil SLR Bibliometrik.
# Rscript analisis.R        semua gambar dan tabel masuk ke folder hasil, lalu buka hasil/galeri.html
# Rscript analisis.R shiny  membuka biblioshiny; muat korpus.xlsx lewat menu Data > Load
BHS <- "id"
if (!l10n_info()[["UTF-8"]]) for (z in c("C.UTF-8", "en_US.UTF-8")) if (nzchar(suppressWarnings(Sys.setlocale("LC_CTYPE", z)))) break
arg <- commandArgs(trailingOnly = TRUE)
berkas <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))
if (length(berkas)) setwd(dirname(normalizePath(berkas)))
perlu <- c("bibliometrix", "ggplot2", "ggrepel", "igraph")
kurang <- perlu[!vapply(perlu, requireNamespace, TRUE, quietly = TRUE)]
if (length(kurang)) {
  message("Memasang paket: ", paste(kurang, collapse = ", "), ". Ini bisa memakan waktu beberapa menit.")
  install.packages(kurang, repos = "https://cloud.r-project.org")
}
suppressPackageStartupMessages({ library(bibliometrix); library(ggplot2); library(ggrepel) })
if (length(arg) && arg[1] == "shiny") {
  biblioshiny()
  quit(save = "no")
}
unlink("hasil", recursive = TRUE)
dir.create("hasil", showWarnings = FALSE)
set.seed(1)

# ---------- data ----------
M <- read.csv("korpus_bibliometrix.csv", encoding = "UTF-8", colClasses = "character", na.strings = "")
M$PY <- as.numeric(M$PY); M$TC <- as.numeric(M$TC)
KW <- M$KW; M$KW <- NULL                       # kata kunci yang sudah disatukan dengan tesaurus
class(M) <- c("bibliometrixDB", "data.frame")
M <- metaTagExtraction(M, Field = "SR")
row.names(M) <- make.unique(as.character(M$SR))
M$SR <- row.names(M)
M <- metaTagExtraction(M, Field = "AU_UN")
save(M, file = "hasil/M.RData")
if (requireNamespace("openxlsx", quietly = TRUE)) openxlsx::write.xlsx(as.data.frame(M), "korpus.xlsx")
M$DE <- KW
M <- M[!is.na(M$PY), ]
belah <- function(x) lapply(strsplit(ifelse(is.na(x), "", x), ";"), function(v) unique(trimws(v[nzchar(trimws(v))])))
KATA <- lapply(belah(M$DE), tolower); PEN <- belah(M$AU); NEG <- belah(M$AU_CO); UN <- belah(M$AU_UN); CR <- belah(M$CR)
SUM <- M$SO; TH <- M$PY; THN <- min(TH):max(TH)
INI <- as.numeric(format(Sys.Date(), "%Y"))
hitung <- function(l) sort(table(unlist(l)), decreasing = TRUE)

# ---------- bahasa dan gaya ----------
L <- function(id, en) if (BHS == "en") en else id
TINTA <- "#191919"; REDUP <- "#666666"; GARIS <- "#e4e4e4"; BIRU <- "#257de0"; ABU <- "#b9b9b9"
WARNA <- c("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
gaya <- theme_minimal(base_size = 13) +
  theme(panel.grid.minor = element_blank(), panel.grid.major = element_line(colour = GARIS, linewidth = .3),
        axis.text = element_text(colour = REDUP), axis.title = element_text(colour = REDUP, size = 12),
        text = element_text(colour = TINTA), legend.position = "top", legend.title = element_blank(),
        plot.margin = margin(12, 18, 10, 10), plot.background = element_rect(fill = "white", colour = NA))
kosong <- theme(axis.text = element_blank(), axis.title = element_blank(), panel.grid.major = element_blank())
ASLI <- if (file.exists("nama_asli.csv")) read.csv("nama_asli.csv", colClasses = "character", fileEncoding = "UTF-8-BOM") else data.frame(kunci = "", asli = "")
rapi <- function(s) {
  i <- match(toupper(s), ASLI$kunci)
  ifelse(is.na(i), rapi_tebak(s), ASLI$asli[i])
}
rapi_tebak <- function(s) {
  s <- ifelse(s == toupper(s), tools::toTitleCase(tolower(s)), s)
  s <- gsub("\\b(Usa|Uk|Uae)\\b", "\\U\\1", s, perl = TRUE)
  s <- gsub("Aandm", "A&M", s)
  gsub("\\bOf\\b", "of", gsub("\\bAnd\\b", "and", s))
}
BULAT <- guides(size = guide_legend(override.aes = list(colour = ABU, alpha = 1)))
orang <- function(s) vapply(strsplit(s, " "), function(v) {
  n <- length(v)
  if (n > 1 && nchar(v[n]) <= 4) paste(c(tools::toTitleCase(tolower(v[-n])), v[n]), collapse = " ") else tools::toTitleCase(tolower(paste(v, collapse = " ")))
}, "")
ringkas <- function(s, n = 46) ifelse(nchar(s) > n, paste0(substr(s, 1, n - 1), "\u2026"), s)
bungkus <- function(s, n = 22) vapply(s, function(x) paste(strwrap(x, n), collapse = "\n"), "")

DAFTAR <- list(); catat <- c()
simpan <- function(nama, p, ket, l = 9, t = 5.5) {
  png(file.path("hasil", paste0(nama, ".png")), width = l, height = t, units = "in", res = 200)
  h <- tryCatch({ suppressWarnings(print(p)); NULL }, error = function(e) e)
  dev.off()
  if (!is.null(h)) { unlink(file.path("hasil", paste0(nama, ".png"))); stop(h) }
  DAFTAR[[nama]] <<- ket
}
tabel <- function(x, nama) write.csv(x, file.path("hasil", paste0(nama, ".csv")), row.names = FALSE)
coba <- function(nama, kode) {
  h <- tryCatch({ force(kode); "OK" }, error = function(e) paste("GAGAL:", gsub("\\s+", " ", conditionMessage(e))))
  while (dev.cur() > 1) dev.off()
  catat <<- c(catat, paste(nama, h))
  message(nama, " ", h)
}
cukup <- function(syarat, pesan) if (!isTRUE(syarat)) stop(pesan, call. = FALSE)
batang <- function(d, x = L("Dokumen", "Documents"), angka = function(v) v) {
  d$nama <- factor(d$nama, levels = rev(d$nama))
  ggplot(d, aes(n, nama)) + geom_col(fill = BIRU, width = .62) +
    geom_text(aes(label = angka(n)), hjust = -.25, size = 3.9, colour = REDUP) +
    scale_x_continuous(expand = expansion(c(0, .1)), breaks = function(z) unique(floor(pretty(z)))) +
    labs(x = x, y = NULL) + gaya + theme(panel.grid.major.y = element_blank(), axis.text.y = element_text(colour = TINTA))
}
atas <- function(tb, k = 12, f = identity) {
  tb <- head(tb, k)
  data.frame(nama = make.unique(f(names(tb))), n = as.integer(tb))
}
sumbu_tahun <- scale_x_continuous(breaks = THN)

# diagram alir statis: d punya kolom x (lapis asal), dari, ke, n
alir <- function(d, judul, jarak = .012, warna = WARNA) {
  lapis <- length(judul); S <- list()
  for (i in 1:lapis) {
    a <- if (i < lapis) tapply(d$n[d$x == i], d$dari[d$x == i], sum) else c()
    b <- if (i > 1) tapply(d$n[d$x == i - 1], d$ke[d$x == i - 1], sum) else c()
    nm <- union(names(a), names(b))
    v <- vapply(nm, function(z) max(if (z %in% names(a)) a[[z]] else 0, if (z %in% names(b)) b[[z]] else 0), 1)
    v <- sort(v, decreasing = TRUE); g <- jarak * (length(v) - 1)
    t <- v / sum(v) * (1 - g); atas <- 1 - c(0, cumsum(t + jarak)[-length(t)])
    S[[i]] <- data.frame(x = i, nama = names(v), n = v, atas = atas, bawah = atas - t)
  }
  P <- list(); k <- 0
  for (i in seq_len(lapis - 1)) {
    e <- d[d$x == i, ]; A <- S[[i]]; B <- S[[i + 1]]
    e <- e[order(match(e$dari, A$nama), match(e$ke, B$nama)), ]
    pa <- setNames(A$atas, A$nama); pb <- setNames(B$atas, B$nama)
    sa <- setNames((A$atas - A$bawah) / A$n, A$nama); sb <- setNames((B$atas - B$bawah) / B$n, B$nama)
    s <- seq(0, 1, length.out = 30); lengkung <- s^2 * (3 - 2 * s)
    for (r in seq_len(nrow(e))) {
      a <- e$dari[r]; b <- e$ke[r]; ta <- e$n[r] * sa[[a]]; tb <- e$n[r] * sb[[b]]; k <- k + 1
      y1 <- pa[[a]] + (pb[[b]] - pa[[a]]) * lengkung; y2 <- pa[[a]] - ta + (pb[[b]] - tb - pa[[a]] + ta) * lengkung
      xx <- i + .04 + s * .92
      P[[k]] <- data.frame(id = k, x = c(xx, rev(xx)), y = c(y1, rev(y2)), w = i)
      pa[[a]] <- pa[[a]] - ta; pb[[b]] <- pb[[b]] - tb
    }
  }
  P <- do.call(rbind, P); S <- do.call(rbind, S)
  S$hj <- ifelse(S$x == lapis, 0, 1); S$lx <- ifelse(S$x == lapis, S$x + .06, S$x - .06)
  ggplot() + geom_polygon(data = P, aes(x, y, group = id, fill = factor(w)), alpha = .28) +
    geom_rect(data = S, aes(xmin = x - .04, xmax = x + .04, ymin = bawah, ymax = atas, fill = factor(x)), colour = "white", linewidth = .4) +
    geom_label(data = S, aes(lx, (atas + bawah) / 2, label = ringkas(nama, 34), hjust = hj), size = 3.4, colour = TINTA,
               fill = alpha("white", .75), label.size = 0, label.padding = unit(.08, "lines")) +
    annotate("text", x = 1:lapis, y = 1.05, label = judul, fontface = "bold", size = 4.2, colour = TINTA) +
    scale_fill_manual(values = rep(warna, 3), guide = "none") +
    coord_cartesian(xlim = c(.35, lapis + .65), clip = "off") + gaya + kosong
}

# jaringan statis dari daftar per dokumen
jaringan <- function(isi, n = 40, minimal = 2, label = identity, nl = 30, satuan = L("Dokumen", "Documents"), hubung = 1) {
  f <- hitung(isi); f <- f[f >= minimal]; f <- head(f, n)
  cukup(length(f) >= 4, L("simpul yang berulang terlalu sedikit", "too few recurring nodes"))
  A <- t(vapply(isi, function(v) names(f) %in% v, logical(length(f)))) * 1
  K <- crossprod(A); diag(K) <- 0; K[K < hubung] <- 0
  dimnames(K) <- list(names(f), names(f))
  g <- igraph::graph_from_adjacency_matrix(K, mode = "undirected", weighted = TRUE)
  g <- igraph::delete_vertices(g, igraph::degree(g) == 0)
  cukup(igraph::vcount(g) >= 4, L("sambungan antarsimpul terlalu sedikit", "too few links"))
  k <- igraph::membership(igraph::cluster_louvain(g))
  k <- match(k, as.integer(names(sort(table(k), decreasing = TRUE))))
  l <- igraph::layout_with_fr(g, niter = 3000, weights = sqrt(igraph::E(g)$weight))
  l <- apply(l, 2, function(z) (rank(z) / length(z) + (z - min(z)) / max(1e-9, diff(range(z)))) / 2)
  s <- data.frame(nama = igraph::V(g)$name, x = l[, 1], y = l[, 2], n = as.integer(f[igraph::V(g)$name]),
                  klaster = k, derajat = igraph::degree(g), kekuatan = igraph::strength(g))
  s$sentral <- igraph::betweenness(g, weights = 1 / igraph::E(g)$weight)
  e <- igraph::as_data_frame(g); i <- match(e$from, s$nama); j <- match(e$to, s$nama)
  e <- data.frame(x = s$x[i], y = s$y[i], X = s$x[j], Y = s$y[j], w = e$weight, k = ifelse(s$klaster[i] == s$klaster[j], s$klaster[i], 0))
  s$label <- ifelse(rank(-s$n * 1e4 - s$kekuatan, ties.method = "first") <= nl, label(s$nama), NA)
  w <- function(z) factor(ifelse(z == 0 | z > length(WARNA), "lain", z), levels = c(seq_along(WARNA), "lain"))
  list(s = s, e = e, tepi = nrow(e), p = ggplot() +
    geom_segment(data = e, aes(x, y, xend = X, yend = Y, linewidth = w, colour = w(k)), alpha = .3) +
    geom_point(data = s, aes(x, y, size = n, colour = w(klaster)), alpha = .95) +
    geom_text_repel(data = s[!is.na(s$label), ], aes(x, y, label = label), size = 3.5, colour = TINTA, seed = 1, max.overlaps = Inf,
                    segment.colour = ABU, segment.size = .25, bg.color = "white", bg.r = .15, box.padding = .3) +
    scale_colour_manual(values = c(setNames(WARNA, seq_along(WARNA)), lain = ABU), guide = "none", drop = FALSE) +
    scale_size_area(max_size = 13, name = satuan, breaks = function(z) unique(round(pretty(z, 3)))) + BULAT +
    scale_linewidth(range = c(.25, 2.2), guide = "none") + gaya + kosong +
    theme(legend.title = element_text(size = 11, colour = REDUP)))
}

# ---------- ikhtisar ----------
H <- biblioAnalysis(M, sep = ";")
NT <- as.integer(table(factor(TH, THN)))
coba("ringkasan", {
  S <- summary(H, k = 20, pause = FALSE, verbose = FALSE)
  tabel(S$MainInformationDF, "ringkasan")
})
coba("produksi-tahunan", {
  d <- data.frame(t = THN, n = NT, k = cumsum(NT)); tabel(setNames(d, c("tahun", "dokumen", "kumulatif")), "produksi-tahunan")
  d$b <- d$t >= INI
  simpan("produksi-tahunan", ggplot(d, aes(t, n)) + geom_col(aes(alpha = b), fill = BIRU, width = .6) +
    geom_text(aes(label = n), vjust = -.6, colour = REDUP, size = 4) + scale_alpha_manual(values = c("FALSE" = 1, "TRUE" = .5), guide = "none") +
    scale_x_continuous(breaks = THN, labels = ifelse(THN >= INI, paste0(THN, "*"), THN)) +
    scale_y_continuous(expand = expansion(c(0, .12))) + labs(x = NULL, y = L("Dokumen", "Documents"),
      caption = if (any(d$b)) L("* tahun berjalan, belum lengkap", "* current year, incomplete")) + gaya + theme(panel.grid.major.x = element_blank()),
    L("Produksi ilmiah per tahun", "Annual scientific production"))
})
coba("sitasi-tahunan", {
  d <- aggregate(TC ~ PY, M, mean); d$r <- d$TC / (INI - d$PY + 1); tabel(setNames(d, c("tahun", "rata_sitasi", "rata_per_tahun")), "sitasi-tahunan")
  simpan("sitasi-tahunan", ggplot(d, aes(PY, r)) + geom_line(colour = BIRU, linewidth = .9) + geom_point(colour = BIRU, size = 3) +
    geom_text(aes(label = sprintf("%.1f", r)), vjust = -1, colour = REDUP, size = 4) + sumbu_tahun + scale_y_continuous(limits = c(0, max(d$r) * 1.15)) +
    labs(x = NULL, y = L("Rata-rata sitasi per dokumen per tahun", "Mean citations per document per year")) + gaya,
    L("Rata-rata sitasi per dokumen per tahun", "Average citations per document per year"))
})
coba("tiga-bidang", {
  a <- names(head(hitung(NEG), 8)); k <- names(head(hitung(KATA), 10)); s <- names(head(sort(table(SUM), decreasing = TRUE), 8))
  cukup(length(a) > 1 && length(k) > 2, "data negara atau kata kunci kurang")
  g <- function(x, X, Y) { z <- do.call(rbind, Map(function(u, v) if (length(u) && length(v)) expand.grid(dari = u, ke = v, stringsAsFactors = FALSE),
    lapply(X, intersect, if (x == 1) a else k), lapply(Y, intersect, if (x == 1) k else s)))
    z <- aggregate(list(n = rep(1, nrow(z))), z, sum); cbind(x = x, z) }
  d <- rbind(g(1, NEG, KATA), g(2, KATA, as.list(SUM)))
  d$dari <- ifelse(d$x == 1, rapi(d$dari), d$dari); d$ke <- ifelse(d$x == 2, ringkas(rapi(d$ke), 34), d$ke)
  simpan("tiga-bidang", alir(d, L(c("Negara", "Kata kunci", "Sumber"), c("Country", "Keyword", "Source"))),
         L("Keterkaitan negara, kata kunci, dan sumber (three-field plot)", "Three-field plot of countries, keywords, and sources"), 11, 7)
})

# ---------- sumber ----------
coba("sumber-teratas", { tb <- sort(table(SUM), decreasing = TRUE); tabel(data.frame(sumber = names(tb), dokumen = as.integer(tb)), "sumber-teratas")
  simpan("sumber-teratas", batang(atas(tb, 12, function(z) ringkas(rapi(z), 52))), L("Sumber dengan dokumen terbanyak", "Most relevant sources")) })
coba("bradford", {
  B <- bradford(M)$table; names(B)[1:5] <- c("sumber", "peringkat", "frek", "kum", "zona"); tabel(B, "bradford")
  z <- as.integer(gsub("\\D", "", B$zona)); B$z <- factor(z)
  g <- aggregate(peringkat ~ z, B, max)
  simpan("bradford", ggplot(B, aes(peringkat, kum)) + annotate("rect", xmin = 1, xmax = g$peringkat[1] + .5, ymin = 0, ymax = Inf, fill = BIRU, alpha = .1) +
    geom_line(colour = BIRU, linewidth = .9) + geom_point(aes(colour = z), size = 2.4) + scale_x_log10() +
    scale_colour_manual(values = WARNA[1:3], labels = paste(L("Zona", "Zone"), 1:3, paste0("(", as.integer(table(B$z)), L(" sumber)", " sources)")))) +
    labs(x = L("Peringkat sumber (skala log)", "Source rank (log scale)"), y = L("Dokumen kumulatif", "Cumulative documents")) + gaya,
    L("Sebaran sumber menurut hukum Bradford", "Core sources by Bradford's law"))
})
garis <- function(l, k = 6, f = identity) {
  nm <- names(head(hitung(l), k)); d <- do.call(rbind, lapply(nm, function(z) data.frame(nama = f(z), t = THN,
    n = cumsum(vapply(THN, function(y) sum(vapply(l[TH == y], function(v) z %in% v, TRUE)), 1)))))
  d$nama <- factor(d$nama, levels = unique(d$nama)); u <- d[d$t == max(THN), ]
  ggplot(d, aes(t, n, colour = nama)) + geom_line(linewidth = .9) + geom_point(size = 2) +
    geom_text_repel(data = u, aes(label = ringkas(as.character(nama), 30)), hjust = 0, nudge_x = .1, direction = "y", size = 3.7, colour = TINTA, segment.colour = ABU, seed = 1) +
    scale_colour_manual(values = WARNA, guide = "none") + scale_x_continuous(breaks = THN, limits = c(min(THN), max(THN) + diff(range(THN)) * .45)) +
    labs(x = NULL, y = L("Dokumen kumulatif", "Cumulative documents")) + gaya
}
coba("pertumbuhan-sumber", simpan("pertumbuhan-sumber", garis(as.list(SUM), 6, rapi), L("Pertumbuhan sumber teratas", "Growth of leading sources")))

# ---------- penulis, institusi, negara ----------
coba("penulis-teratas", { tb <- hitung(PEN); tabel(data.frame(penulis = names(tb), dokumen = as.integer(tb)), "penulis-teratas")
  simpan("penulis-teratas", batang(atas(tb, 12, orang)), L("Penulis dengan dokumen terbanyak", "Most productive authors")) })
coba("penulis-waktu", {
  nm <- names(head(hitung(PEN), 12)); d <- do.call(rbind, lapply(nm, function(z) { i <- vapply(PEN, function(v) z %in% v, TRUE)
    a <- aggregate(list(n = rep(1, sum(i)), tc = M$TC[i]), list(t = TH[i]), sum); cbind(nama = orang(z), a) }))
  d$nama <- factor(d$nama, levels = rev(unique(d$nama))); d$c <- d$tc / (INI - d$t + 1)
  simpan("penulis-waktu", ggplot(d, aes(t, nama)) + geom_line(aes(group = nama), colour = ABU, linewidth = .7) + geom_point(aes(size = n, colour = c)) +
    scale_colour_gradient(low = "#84b9f3", high = "#0e3d7e", name = L("Sitasi per tahun", "Citations per year")) +
    scale_size_area(max_size = 9, breaks = 1:max(d$n), name = L("Dokumen", "Documents")) + BULAT + sumbu_tahun + labs(x = NULL, y = NULL) + gaya +
    theme(legend.title = element_text(size = 11, colour = REDUP), axis.text.y = element_text(colour = TINTA)),
    L("Produksi penulis menurut waktu", "Authors' production over time"))
})
coba("lotka", {
  f <- table(hitung(PEN)); d <- data.frame(k = as.integer(names(f)), n = as.integer(f)); d$p <- d$n / sum(d$n)
  r <- d$p[d$k == min(d$k)] / d$k^2; d$teori <- (1 / d$k^2) / sum(1 / (1:50)^2); tabel(setNames(d, c("dokumen", "penulis", "proporsi", "teoretis")), "lotka")
  z <- rbind(data.frame(k = d$k, p = d$p, s = L("Teramati", "Observed")), data.frame(k = d$k, p = d$teori, s = L("Teoretis (beta = 2)", "Theoretical (beta = 2)")))
  simpan("lotka", ggplot(z, aes(k, p, colour = s, linetype = s)) + geom_line(linewidth = .9) + geom_point(size = 2.6) +
    scale_colour_manual(values = setNames(c(BIRU, REDUP), unique(z$s))) + scale_linetype_manual(values = setNames(c("solid", "dashed"), unique(z$s))) + scale_x_continuous(breaks = d$k) + scale_y_continuous(labels = function(v) paste0(round(100 * v), "%")) +
    labs(x = L("Dokumen per penulis", "Documents per author"), y = L("Bagian penulis", "Share of authors")) + gaya, L("Produktivitas penulis dan hukum Lotka", "Author productivity and Lotka's law"))
})
coba("institusi-teratas", { tb <- hitung(UN); tb <- tb[!grepl("NOTREPORTED|TIDAK DIKETAHUI|^NA$", names(tb))]; cukup(length(tb) > 2, "data afiliasi kurang")
  tabel(data.frame(institusi = names(tb), dokumen = as.integer(tb)), "institusi-teratas")
  simpan("institusi-teratas", batang(atas(tb, 12, function(z) ringkas(rapi(z), 52))), L("Institusi dengan dokumen terbanyak", "Most relevant affiliations")) })
coba("negara-scp-mcp", {
  a <- vapply(NEG, function(v) if (length(v)) v[1] else NA_character_, ""); m <- lengths(NEG) > 1; i <- !is.na(a); cukup(sum(i) > 4, "data negara kurang")
  d <- as.data.frame(table(nama = a[i], j = factor(ifelse(m[i], "MCP", "SCP"), c("MCP", "SCP"))), stringsAsFactors = FALSE)
  u <- names(head(sort(table(a[i]), decreasing = TRUE), 12)); w <- reshape(d, idvar = "nama", timevar = "j", direction = "wide"); tabel(setNames(w, c("negara", "MCP", "SCP")), "negara-scp-mcp")
  d <- d[d$nama %in% u, ]; d$nama <- factor(rapi(d$nama), levels = rev(rapi(u))); d$j <- factor(d$j, c("MCP", "SCP"))
  simpan("negara-scp-mcp", ggplot(d, aes(Freq, nama, fill = j)) + geom_col(width = .62, colour = "white", linewidth = .4) +
    scale_fill_manual(values = c(SCP = BIRU, MCP = "#f47230"), breaks = c("SCP", "MCP"), labels = L(c("Satu negara (SCP)", "Lintas negara (MCP)"), c("Single country (SCP)", "Multiple countries (MCP)"))) +
    scale_x_continuous(expand = expansion(c(0, .05))) + labs(x = L("Dokumen menurut negara penulis pertama", "Documents by first author's country"), y = NULL) + gaya + theme(panel.grid.major.y = element_blank(), axis.text.y = element_text(colour = TINTA)),
    L("Negara penulis pertama dan kerja sama lintas negara", "First authors' countries and international collaboration"))
})
coba("negara-waktu", simpan("negara-waktu", garis(NEG, 6, rapi), L("Produksi negara menurut waktu", "Countries' production over time")))
coba("negara-sitasi", {
  a <- vapply(NEG, function(v) if (length(v)) v[1] else NA_character_, ""); d <- aggregate(list(n = M$TC), list(nama = a), sum); d <- head(d[order(-d$n), ], 12); d$nama <- rapi(d$nama); tabel(d, "negara-sitasi")
  simpan("negara-sitasi", batang(d, L("Sitasi", "Citations")), L("Negara penulis pertama dengan sitasi terbanyak", "Most cited countries"))
})
coba("peta-dunia", {
  if (!requireNamespace("maps", quietly = TRUE)) try(install.packages("maps", repos = "https://cloud.r-project.org"), silent = TRUE)
  cukup(requireNamespace("maps", quietly = TRUE), "paket maps tidak terpasang")
  e <- new.env(); data("countries", package = "bibliometrix", envir = e); C <- e$countries; f <- hitung(NEG)
  W <- map_data("world"); W$k <- toupper(W$region); W$k[W$k == "SOUTH KOREA"] <- "KOREA"; W$k[W$k == "UK"] <- "UNITED KINGDOM"
  ganti <- c("UNITED KINGDOM" = "UNITED KINGDOM"); W$n <- as.integer(f[W$k]); W <- W[W$region != "Antarctica", ]
  E <- do.call(rbind, lapply(NEG, function(v) if (length(v) > 1) as.data.frame(t(combn(sort(v), 2)))))
  p <- ggplot() + geom_polygon(data = W, aes(long, lat, group = group, fill = n), colour = "white", linewidth = .1)
  if (!is.null(E)) { E <- aggregate(list(w = rep(1, nrow(E))), E, sum); i <- match(E$V1, C$countries); j <- match(E$V2, C$countries)
    E <- cbind(E, x = C$Longitude[i], y = C$Latitude[i], X = C$Longitude[j], Y = C$Latitude[j]); tabel(E[, 1:3], "kolaborasi-negara"); E <- E[stats::complete.cases(E), ]
    if (nrow(E)) p <- p + geom_curve(data = E, aes(x, y, xend = X, yend = Y, linewidth = w), curvature = .2, colour = "#f47230", alpha = .55) + scale_linewidth(range = c(.3, 1.8), guide = "none") }
  simpan("peta-dunia", p + scale_fill_gradient(low = "#b6d5f8", high = "#0e3d7e", na.value = "#ececec", name = L("Dokumen", "Documents"), breaks = function(z) unique(round(pretty(z, 4)))) +
    coord_quickmap(ylim = c(-55, 80), expand = FALSE) + gaya + kosong + theme(legend.title = element_text(size = 11, colour = REDUP), legend.key.width = unit(1.4, "cm")), L("Sebaran negara dan garis kerja samanya", "Country production and collaboration map"), 10, 5.6)
})

# ---------- dokumen dan rujukan ----------
singkat <- function(i) { a <- vapply(PEN[i], function(v) if (length(v)) v[1] else "?", ""); a <- vapply(strsplit(orang(a), " "), function(v) if (length(v) > 1) paste(v[-length(v)], collapse = " ") else v, ""); paste0(a, " (", TH[i], ")") }
coba("dokumen-tersitasi", { i <- head(order(-M$TC), 12)
  simpan("dokumen-tersitasi", batang(data.frame(nama = make.unique(paste0(singkat(i), " ", ringkas(rapi(M$TI[i]), 38))), n = M$TC[i]), L("Sitasi", "Citations")), L("Dokumen paling banyak dikutip", "Most globally cited documents")) })
E0 <- if (file.exists("sitasi_internal.csv")) read.csv("sitasi_internal.csv", colClasses = "character", fileEncoding = "UTF-8-BOM") else data.frame(dari = character(), ke = character())
E0 <- E0[E0$dari %in% M$UT & E0$ke %in% M$UT & E0$dari != E0$ke, ]
coba("dokumen-tersitasi-lokal", { f <- sort(table(E0$ke), decreasing = TRUE); cukup(length(f) >= 3, "sitasi antardokumen korpus terlalu sedikit"); i <- match(names(head(f, 12)), M$UT)
  simpan("dokumen-tersitasi-lokal", batang(data.frame(nama = make.unique(paste0(singkat(i), " ", ringkas(rapi(M$TI[i]), 38))), n = as.integer(head(f, 12))), L("Dikutip oleh dokumen korpus", "Local citations")), L("Dokumen yang paling banyak dikutip di dalam korpus", "Most locally cited documents")) })
RUJ <- lapply(CR, function(v) v[nchar(v) > 6])
coba("rujukan-teratas", { tb <- hitung(RUJ); cukup(length(tb) > 5 && tb[1] > 1, "rujukan yang berulang terlalu sedikit"); tabel(data.frame(rujukan = names(tb), dikutip = as.integer(tb))[1:min(100, length(tb)), ], "rujukan-teratas")
  simpan("rujukan-teratas", batang(atas(tb, 14, function(z) ringkas(rapi(z), 60)), L("Dikutip oleh dokumen korpus", "Times cited in corpus")), L("Rujukan yang paling banyak dipakai korpus", "Most cited references"), 10, 5.8) })
coba("tahun-rujukan", { y <- as.integer(regmatches(unlist(RUJ), regexpr("(19|20)[0-9]{2}", unlist(RUJ)))); y <- y[y <= INI]; cukup(length(y) > 20, "tahun rujukan tidak terbaca")
  d <- data.frame(t = min(y):max(y)); d$n <- as.integer(table(factor(y, d$t))); d$med <- vapply(seq_along(d$t), function(i) d$n[i] - median(d$n[max(1, i - 2):min(nrow(d), i + 2)]), 1); tabel(setNames(d, c("tahun", "rujukan", "selisih_median")), "tahun-rujukan"); d <- d[d$t >= quantile(y, .02), ]
  simpan("tahun-rujukan", ggplot(d, aes(t, n)) + geom_col(fill = BIRU, width = .65) + scale_y_continuous(expand = expansion(c(0, .08))) + labs(x = L("Tahun terbit rujukan", "Reference publication year"), y = L("Rujukan", "Cited references")) + gaya, L("Sebaran tahun rujukan (RPYS)", "Reference publication year spectroscopy")) })
coba("historiograf", { f <- table(E0$ke); s <- union(names(head(sort(f, decreasing = TRUE), 22)), character()); e <- E0[E0$dari %in% s & E0$ke %in% s, ]; cukup(nrow(e) >= 4, "sitasi antardokumen korpus terlalu sedikit"); s <- unique(c(e$dari, e$ke)); i <- match(s, M$UT)
  g <- igraph::graph_from_data_frame(e, vertices = s); y <- rank(igraph::layout_with_fr(g)[, 2], ties.method = "first"); d <- data.frame(id = s, x = TH[i] + (y %% 3 - 1) * .12, y = y, n = as.integer(f[s]), l = singkat(i)); d$n[is.na(d$n)] <- 0
  a <- match(e$dari, d$id); b <- match(e$ke, d$id); k <- data.frame(x = d$x[a], y = d$y[a], X = d$x[b], Y = d$y[b])
  simpan("historiograf", ggplot() + geom_segment(data = k, aes(x, y, xend = X, yend = Y), colour = ABU, linewidth = .4, arrow = arrow(length = unit(.14, "cm"), type = "closed")) + geom_point(data = d, aes(x, y, size = n), colour = BIRU) +
    geom_text_repel(data = d, aes(x, y, label = l), size = 3.5, colour = TINTA, seed = 1, bg.color = "white", bg.r = .15, max.overlaps = Inf, segment.colour = ABU) + scale_size_area(max_size = 10, name = L("Dikutip di korpus", "Local citations")) + sumbu_tahun + labs(x = NULL, y = NULL) + gaya + theme(axis.text.y = element_blank(), panel.grid.major.y = element_blank(), legend.title = element_text(size = 11, colour = REDUP)), L("Historiograf sitasi di dalam korpus", "Historiograph of direct citations"), 10, 6.5) })

# ---------- kata kunci ----------
tk <- hitung(KATA)
coba("kata-teratas", { tabel(data.frame(kata = names(tk), dokumen = as.integer(tk)), "kata-teratas"); simpan("kata-teratas", batang(atas(tk, 15)), L("Kata kunci yang paling sering muncul", "Most frequent keywords")) })
coba("awan-kata", { f <- head(tk[tk > 1], 60); cukup(length(f) > 5, "kata kunci berulang terlalu sedikit"); u <- 4 + 9 * sqrt((f - min(f)) / max(1, max(f) - min(f)))
  K <- NULL; for (i in seq_along(f)) { w <- nchar(names(f)[i]) * u[i] * .58 + 3; h <- u[i] * 1.25; for (s in seq(0, 900, .2)) { x <- .16 * s * cos(s) * 1.6; y <- .16 * s * sin(s) * .8
    if (is.null(K) || !any(abs(K$x - x) < (K$w + w) / 2 & abs(K$y - y) < (K$h + h) / 2)) break }; K <- rbind(K, data.frame(k = names(f)[i], x, y, w, h, u = as.numeric(u[i]), n = as.integer(f[i]))) }
  r <- max(max(abs(K$x) + K$w / 2) / 118, max(abs(K$y) + K$h / 2) / 64)
  simpan("awan-kata", ggplot(K, aes(x, y, label = k, colour = n)) + geom_text(size = K$u / r, fontface = "bold") + scale_colour_gradient(low = "#6aabf1", high = "#0e3d7e", guide = "none") + coord_fixed(xlim = c(-1, 1) * 120 * r, ylim = c(-1, 1) * 66 * r) + gaya + kosong, L("Awan kata kunci", "Keyword cloud"), 10, 5.6) })
coba("peta-pohon", { f <- head(tk, 24); v <- as.numeric(f) / sum(f); H0 <- NULL; x <- 0; y <- 0; w <- 1.7; h <- 1 / 1.7; v <- v; i <- 1
  buruk <- function(z, s) { a <- sum(z) / s; max(pmax(a / (z / a), (z / a) / a)) }
  while (i <= length(v)) { s <- min(w, h); j <- i; while (j < length(v) && buruk(v[i:(j + 1)], s) <= buruk(v[i:j], s)) j <- j + 1; z <- v[i:j]; a <- sum(z) / s
    if (w >= h) { b <- z / a; q <- cumsum(c(0, b)); H0 <- rbind(H0, data.frame(k = i:j, x1 = x, x2 = x + a, y1 = y + head(q, -1), y2 = y + q[-1])); x <- x + a; w <- w - a
    } else { b <- z / a; q <- cumsum(c(0, b)); H0 <- rbind(H0, data.frame(k = i:j, x1 = x + head(q, -1), x2 = x + q[-1], y1 = y, y2 = y + a)); y <- y + a; h <- h - a }; i <- j + 1 }
  H0$n <- as.integer(f)[H0$k]; H0$l <- paste0(mapply(function(s, b) paste(strwrap(s, max(8, b)), collapse = "\n"), names(f)[H0$k], floor((H0$x2 - H0$x1) * 62)), "\n", H0$n)
  simpan("peta-pohon", ggplot(H0) + geom_rect(aes(xmin = x1, xmax = x2, ymin = -y1, ymax = -y2, fill = n), colour = "white", linewidth = 1.2) + geom_text(aes((x1 + x2) / 2, -(y1 + y2) / 2, label = l, colour = n > max(n) * .6), size = 3.5, lineheight = .95) +
    scale_fill_gradient(low = "#cce3fd", high = "#1757ac", guide = "none") + scale_colour_manual(values = c("TRUE" = "white", "FALSE" = TINTA), guide = "none") + gaya + kosong, L("Peta pohon kata kunci (jumlah dokumen)", "Keyword treemap (documents)"), 10, 5.8) })
coba("pertumbuhan-kata", simpan("pertumbuhan-kata", garis(KATA, 8), L("Pertumbuhan kata kunci", "Keyword growth"), 9.5, 6))
coba("tren-topik", { n <- max(2, ceiling(length(KATA) / 50)); nm <- names(tk[tk >= n]); cukup(length(nm) > 3, "kata kunci berulang terlalu sedikit")
  d <- do.call(rbind, lapply(nm, function(z) { t <- TH[vapply(KATA, function(v) z %in% v, TRUE)]; q <- quantile(t, c(.25, .5, .75), type = 1); data.frame(kata = z, n = length(t), a = q[1], m = q[2], b = q[3]) }))
  d <- d[order(d$m, -d$n), ]; d <- do.call(rbind, lapply(split(d, d$m), head, 7)); tabel(setNames(d, c("kata", "dokumen", "kuartil1", "median", "kuartil3")), "tren-topik"); d$kata <- factor(d$kata, levels = d$kata[order(d$m, d$n)])
  simpan("tren-topik", ggplot(d) + geom_segment(aes(a, kata, xend = b, yend = kata), colour = "#9dc8f7", linewidth = 1.6) + geom_point(aes(m, kata, size = n), colour = BIRU) + scale_size_area(max_size = 9, name = L("Dokumen", "Documents"), breaks = function(z) unique(round(pretty(z, 3)))) + sumbu_tahun + labs(x = NULL, y = NULL) + gaya + theme(legend.title = element_text(size = 11, colour = REDUP), axis.text.y = element_text(colour = TINTA)), L("Tren topik: median tahun dan rentang kuartil", "Trend topics: median year and interquartile range"), 9, 6.5) })
coba("burst", { D <- NT; ada <- D > 0; hasil <- NULL      # automaton dua keadaan Kleinberg (2003), s = 2, gamma = 1
  jalan <- function(sk, gm) { h <- NULL; for (z in names(tk[tk >= 3])) { r <- vapply(THN, function(y) sum(vapply(KATA[TH == y], function(v) z %in% v, TRUE)), 1); p0 <- sum(r) / sum(D); p1 <- min(.9999, sk * p0); if (p0 >= .9999) next
    c0 <- -dbinom(r, D, p0, log = TRUE); c1 <- -dbinom(r, D, p1, log = TRUE); g <- gm * log(length(THN)); a <- c(0, Inf); J <- NULL
    for (t in seq_along(THN)) { m0 <- which.min(a); m1 <- which.min(a + c(g, 0)); J <- rbind(J, c(m0, m1)); a <- c(min(a) + c0[t], min(a + c(g, 0)) + c1[t]) }
    s <- integer(length(THN)); s[length(s)] <- which.min(a); if (length(s) > 1) for (t in length(s):2) s[t - 1] <- J[t, s[t]]
    if (any(s == 2)) { q <- rle(s); e <- cumsum(q$lengths); b <- e - q$lengths + 1; k <- which(q$values == 2); h <- rbind(h, data.frame(kata = z, mulai = THN[b[k]], selesai = THN[e[k]], bobot = mapply(function(u, v) sum(c0[u:v] - c1[u:v]), b[k], e[k]))) } }; h }
  hasil <- jalan(2, 1); ket <- "s = 2, gamma = 1"; if (is.null(hasil)) { hasil <- jalan(2, .5); ket <- "s = 2, gamma = 0,5" }
  cukup(!is.null(hasil), L("tidak ada kata kunci yang melonjak", "no keyword burst detected")); hasil <- hasil[order(hasil$mulai, -hasil$bobot), ]; hasil$pengaturan <- ket; tabel(hasil, "burst"); d <- head(hasil[order(-hasil$bobot), ], 15); d <- d[order(d$mulai, -d$bobot), ]; d$kata <- factor(d$kata, levels = rev(unique(d$kata)))
  simpan("burst", ggplot(d) + geom_segment(aes(min(THN) - .4, kata, xend = max(THN) + .4, yend = kata), colour = GARIS, linewidth = 3) + geom_segment(aes(mulai - .4, kata, xend = selesai + .4, yend = kata), colour = "#f47230", linewidth = 3) + geom_text(aes(max(THN) + .5, kata, label = sprintf("%.1f", bobot)), hjust = 0, size = 3.6, colour = REDUP) + scale_x_continuous(breaks = THN, limits = c(min(THN) - .4, max(THN) + .9)) + labs(x = NULL, y = NULL, caption = paste(L("Angka di kanan adalah bobot lonjakan.", "Numbers show burst weight."), ket)) + gaya + theme(panel.grid.major = element_blank(), axis.text.y = element_text(colour = TINTA)), L("Lonjakan kata kunci (algoritma Kleinberg)", "Keyword bursts (Kleinberg)"), 9, 5) })

# ---------- struktur konseptual ----------
minf <- max(2, ceiling(length(KATA) * .02))
coba("jaringan-kata", { J <- jaringan(KATA, 45, minf); tabel(J$s[, c("nama", "n", "klaster", "derajat", "kekuatan", "sentral")], "jaringan-kata"); simpan("jaringan-kata", J$p, L("Jaringan kemunculan bersama kata kunci", "Keyword co-occurrence network"), 10, 7) })
coba("peta-tematik", {
  P <- thematicMap(M, field = "DE", n = 250, minfreq = max(2, round(1000 * minf / nrow(M))), stemming = FALSE, size = .5, n.labels = 3, repel = TRUE); C <- P$clusters; tabel(C, "peta-tematik")
  d <- data.frame(x = rank(C$rcentrality), y = rank(C$rdensity), n = C$freq); W <- P$words; d$l <- vapply(C$name, function(z) { q <- W[W$Cluster_Label == z, ]; paste(head(q$Words[order(-q$Occurrences)], 3), collapse = "\n") }, ""); m <- (nrow(d) + 1) / 2; a <- nrow(d) + .9
  q <- data.frame(x = c(.15, a, .15, a), y = c(a, a, .15, .15), hj = c(0, 1, 0, 1), l = L(c("Tema khusus", "Tema motor", "Tema muncul atau meredup", "Tema dasar"), c("Niche themes", "Motor themes", "Emerging or declining", "Basic themes")))
  simpan("peta-tematik", ggplot(d, aes(x, y)) + geom_vline(xintercept = m, colour = ABU, linetype = "dashed") + geom_hline(yintercept = m, colour = ABU, linetype = "dashed") + geom_text(data = q, aes(label = l, hjust = hj), colour = REDUP, size = 4, fontface = "italic") + geom_point(aes(size = n), colour = BIRU, alpha = .3) +
    geom_text_repel(aes(label = l), size = 3.6, lineheight = .92, colour = TINTA, seed = 1, point.size = NA, force = .4, bg.color = "white", bg.r = .12) + scale_size_area(max_size = 34, guide = "none") + coord_cartesian(xlim = c(.1, a), ylim = c(.1, a)) + scale_x_continuous(breaks = NULL) + scale_y_continuous(breaks = NULL) +
    labs(x = L("Sentralitas (peringkat): keterkaitan antartema \u2192", "Centrality (rank): relevance \u2192"), y = L("Kepadatan (peringkat): perkembangan tema \u2192", "Density (rank): development \u2192")) + gaya, L("Peta tematik", "Thematic map"), 9.5, 7) })
coba("evolusi-tema", { k <- cumsum(NT) / sum(NT); pot <- c(); s <- 0; for (i in seq_along(THN)[-length(THN)]) if (k[i] - s >= .12 && 1 - k[i] >= .12) { pot <- c(pot, THN[i]); s <- k[i] }
  cukup(length(pot) >= 1, "rentang tahun terlalu pendek"); if (length(pot) > 3) pot <- pot[round(seq(1, length(pot), length.out = 3))]
  Z <- suppressWarnings(thematicEvolution(M, field = "DE", years = pot, n = 250, minFreq = 2, stemming = FALSE)); d <- Z$Data; tabel(d[, !vapply(d, is.list, TRUE)], "evolusi-tema"); saveRDS(Z, "hasil/evolusi.rds")
  bt <- c(min(THN) - 1, pot, max(THN)); jd <- vapply(seq_len(length(bt) - 1), function(i) if (bt[i] + 1 == bt[i + 1]) paste(bt[i + 1]) else paste0(bt[i] + 1, "\u2013", bt[i + 1]), "")
  nd <- Z$Nodes; e <- Z$Edges; nm <- trimws(gsub("--.*|\n.*", "", as.character(nd$label))); lp <- as.integer(as.character(nd$slice)); e <- e[e$Inclusion > 0 & lp[e$from + 1] < length(jd), ]
  r <- data.frame(x = lp[e$from + 1], dari = nm[e$from + 1], ke = nm[e$to + 1], n = e$Inc_Weighted); r <- r[r$n > 0, ]; cukup(nrow(r) > 1, "tema tidak bersambung antarperiode")
  simpan("evolusi-tema", alir(r, jd, .03), L("Evolusi tema antarperiode", "Thematic evolution"), 10, 6) })
coba("struktur-faktorial", { f <- names(tk[tk >= max(2, minf)]); f <- head(f, 45); cukup(length(f) >= 8, "kata kunci berulang terlalu sedikit"); A <- t(vapply(KATA, function(v) f %in% v, logical(length(f)))) * 1; colnames(A) <- f; A <- A[rowSums(A) > 1, ]; A <- A[, colSums(A) > 0]
  P <- A / sum(A); r <- rowSums(P); k <- colSums(P); s <- svd(diag(1 / sqrt(r)) %*% (P - r %o% k) %*% diag(1 / sqrt(k))); X <- diag(1 / sqrt(k)) %*% s$v[, 1:2] %*% diag(s$d[1:2]); v <- 100 * s$d^2 / sum(s$d^2)
  X[] <- apply(X, 2, function(z) sign(z) * sqrt(abs(z))); h <- hclust(dist(X), "ward.D2"); g <- cutree(h, k = 1 + min(4, max(1, which.max(rev(tail(diff(h$height), 5)))))); d <- data.frame(kata = colnames(A), x = X[, 1], y = X[, 2], k = factor(g), n = colSums(A)); tabel(d, "struktur-faktorial")
  b <- do.call(rbind, lapply(split(d, d$k), function(z) z[chull(z$x, z$y), ]))
  simpan("struktur-faktorial", ggplot(d, aes(x, y, colour = k)) + geom_hline(yintercept = 0, colour = GARIS) + geom_vline(xintercept = 0, colour = GARIS) + geom_polygon(data = b, aes(fill = k), alpha = .1, linewidth = .3) + geom_point(aes(size = n)) + geom_text_repel(aes(label = kata), colour = TINTA, size = 3.4, seed = 1, max.overlaps = 25, segment.colour = ABU, bg.color = "white", bg.r = .12) + scale_colour_manual(values = WARNA, guide = "none") + scale_fill_manual(values = WARNA, guide = "none") + scale_size_area(max_size = 7, guide = "none") +
    labs(x = sprintf("%s 1 (%.1f%%)", L("Dimensi", "Dimension"), v[1]), y = sprintf("%s 2 (%.1f%%)", L("Dimensi", "Dimension"), v[2]), caption = L("Analisis korespondensi; sumbu ditampilkan dalam skala akar", "Correspondence analysis; axes on a square-root scale")) + gaya, L("Struktur konseptual (analisis korespondensi kata kunci)", "Conceptual structure (keyword correspondence analysis)"), 10, 7) })

coba("jaringan-kata-tahun", { J <- jaringan(KATA, 45, minf); s <- J$s; s$t <- vapply(s$nama, function(z) mean(TH[vapply(KATA, function(v) z %in% v, TRUE)]), 1)
  simpan("jaringan-kata-tahun", ggplot() + geom_segment(data = J$e, aes(x, y, xend = X, yend = Y), colour = GARIS, linewidth = .4) + geom_point(data = s, aes(x, y, size = n, colour = t)) + geom_text_repel(data = s[!is.na(s$label), ], aes(x, y, label = label), size = 3.5, colour = TINTA, seed = 1, max.overlaps = Inf, bg.color = "white", bg.r = .15, segment.colour = ABU) +
    scale_colour_gradient(low = "#b6d5f8", high = "#0e3d7e", name = L("Rata-rata tahun terbit", "Mean publication year"), breaks = scales::breaks_pretty(3)) + scale_size_area(max_size = 13, guide = "none") + gaya + kosong + theme(legend.title = element_text(size = 11, colour = REDUP), legend.key.width = unit(1.6, "cm")), L("Kata kunci menurut rata-rata tahun terbit (overlay)", "Keyword network by mean publication year"), 10, 7) })

# ---------- struktur intelektual dan sosial ----------
coba("ko-sitasi", { J <- jaringan(RUJ, 40, 3, function(z) ringkas(sub("^([^,]+), ?([0-9]{4}).*", "\\1, \\2", rapi(z)), 30), 26, L("Dikutip", "Cited"), 2); tabel(J$s[, c("nama", "n", "klaster", "derajat", "kekuatan", "sentral")], "ko-sitasi"); simpan("ko-sitasi", J$p, L("Jaringan ko-sitasi rujukan", "Reference co-citation network"), 10, 7) })
coba("kolaborasi-penulis", { J <- jaringan(PEN, 60, 2, orang, 40); simpan("kolaborasi-penulis", J$p, L("Jaringan kolaborasi penulis (paling sedikit dua dokumen)", "Author collaboration network"), 10, 7) })
coba("kolaborasi-institusi", { J <- jaringan(lapply(UN, function(v) v[!grepl("NOTREPORTED|TIDAK DIKETAHUI|^NA$", v)]), 40, 2, function(z) ringkas(rapi(z), 32), 40); simpan("kolaborasi-institusi", J$p, L("Jaringan kolaborasi institusi", "Institution collaboration network"), 10, 7) })
coba("kolaborasi-negara", { J <- jaringan(NEG, 40, 1, rapi, 40); tabel(J$s[, c("nama", "n", "klaster", "derajat", "kekuatan", "sentral")], "kolaborasi-negara-simpul"); simpan("kolaborasi-negara", J$p, L("Jaringan kolaborasi negara", "Country collaboration network"), 10, 7) })

# ---------- galeri dan catatan ----------
BAGIAN <- list(c("Ikhtisar", "produksi-tahunan sitasi-tahunan tiga-bidang"), c("Sumber", "sumber-teratas bradford pertumbuhan-sumber"),
  c("Penulis, institusi, dan negara", "penulis-teratas penulis-waktu lotka institusi-teratas negara-scp-mcp negara-waktu negara-sitasi peta-dunia"),
  c("Dokumen dan rujukan", "dokumen-tersitasi dokumen-tersitasi-lokal rujukan-teratas tahun-rujukan historiograf"),
  c("Kata kunci", "kata-teratas awan-kata peta-pohon pertumbuhan-kata tren-topik burst"),
  c("Struktur konseptual", "jaringan-kata jaringan-kata-tahun peta-tematik evolusi-tema struktur-faktorial"),
  c("Struktur intelektual dan sosial", "ko-sitasi kolaborasi-penulis kolaborasi-institusi kolaborasi-negara"))
aman <- function(s) gsub("<", "&lt;", gsub("&", "&amp;", s))
h <- c('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Galeri bibliometrix</title><style>',
  "body{font:16px/1.5 Arial,sans-serif;color:#191919;max-width:1180px;margin:32px auto;padding:0 16px}h1{font-size:26px}h2{font-size:19px;margin:36px 0 12px}",
  ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,480px),1fr));gap:20px}figure{margin:0;border:1px solid #ddd;padding:12px}img{width:100%;height:auto}figcaption{font-size:14px;color:#444}</style></head><body>",
  sprintf("<h1>Galeri bibliometrix</h1><p>%d dokumen, %d sampai %d. %d gambar. Tabel datanya ada di folder yang sama (.csv).</p>", nrow(M), min(TH), max(TH), length(DAFTAR)))
for (b in BAGIAN) { n <- intersect(strsplit(b[2], " ")[[1]], names(DAFTAR)); if (length(n)) h <- c(h, sprintf('<h2>%s</h2><div class="g">', b[1]), sprintf('<figure><a href="%s.png"><img src="%s.png" alt="%s" loading="lazy"></a><figcaption>%s</figcaption></figure>', n, n, aman(unlist(DAFTAR[n])), aman(unlist(DAFTAR[n]))), "</div>") }
writeLines(c(h, "</body></html>"), "hasil/galeri.html", useBytes = TRUE)
tabel(data.frame(gambar = names(DAFTAR), judul = unlist(DAFTAR)), "daftar-gambar")
writeLines(c(paste("bibliometrix", packageVersion("bibliometrix")), R.version.string, paste("dokumen", nrow(M)), catat), "hasil/catatan.txt")
message(length(DAFTAR), " gambar. Buka hasil/galeri.html")
if (any(grepl("GAGAL", catat))) message("Sebagian analisis tidak bisa dibuat; alasannya ada di hasil/catatan.txt.")

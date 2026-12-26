# [TULIS: title naming the topic, "a systematic and bibliometric literature review", and the years covered]

## Abstract

[TULIS: at most 250 words, in this order: background and problem (1 or 2 sentences), aim, methods (databases, {{n_dipetakan}} documents mapped, {{n_ekstraksi}} studies reviewed), main result for each question with its number, then conclusion and implication. Numbers through tokens only.]

**Keywords:** [TULIS: 4 to 6 keywords]

## 1. Introduction

[TULIS: paragraph 1, the problem. Start from the situation readers face, give its size with a citation, then the consequence of leaving it unsolved.]

[TULIS: paragraph 2, the approach. What has been done so far, from older methods to the approach under review, and why that approach is attractive.]

[TULIS: paragraph 3, the tension. Show results that disagree or a question that remains open, comparing at least two cited studies.]

[TULIS: paragraph 4, earlier reviews. Read {{tbl.tinjauan}}: what they answered, then one firm sentence on what is still unanswered. That is the reason this article exists.]

**{{tbl.tinjauan}}.** Earlier reviews and what they leave unanswered

{{tabel.tinjauan}}

[TULIS: paragraph 5, aim and contributions. Name 2 or 3 contributions that the Results and Discussion actually deliver.]

This review answers the research questions in {{tbl.pertanyaan}}. [TULIS: one or two sentences on why they come in this order, for example from the shape of the field, through design and performance, to gaps.]

**{{tbl.pertanyaan}}.** Research questions, analyses, and tools

{{tabel.pertanyaan}}

## 2. Conceptual Background

[TULIS: 2 to 4 paragraphs. Define the core terms, the taxonomy or types of approach, and the measures or data commonly used. After this section readers should be able to understand every table in the Results. Do not report findings from the corpus here.]

## 3. Methods

### 3.1 Design

This study combines bibliometric analysis with a systematic review [@Ad5ed2a]. Reporting draws on PRISMA 2020 [@A32b3bf]. {{gbr.alur}} summarises the stages: the bibliometric analysis shows the shape of the field, the content review answers the questions on design and performance, and the two are brought together to formulate research gaps.

![{{gbr.alur}}. Review workflow](gambar:alur)

### 3.2 PICOC and search strategy

The scope was defined with PICOC ({{tbl.picoc}}). The query was built from Population, Intervention, and Context only. Comparison and Outcome were applied during screening and extraction, because abstracts often leave them out and relevant articles could be missed.

**{{tbl.picoc}}.** PICOC and search terms

{{tabel.picoc}}

We searched {{basis_data}} on {{tanggal_cari}} ({{tbl.pencarian}}). [TULIS: why these databases and years were chosen, and which databases were not searched.] Equivalent queries for other databases are in Appendix A.

**{{tbl.pencarian}}.** Searches that were run

{{tabel.pencarian}}

Query completeness was tested with {{gold_total}} reference articles selected before the query was run. The query captured {{gold_dapat}} of them ({{tbl.gold}}), and {{rasio_kueri}} of the screened records moved on to the next stage. [TULIS: changes made to the query after this test, if any.]

**{{tbl.gold}}.** Reference articles used to test the query

{{tabel.gold}}

### 3.3 Eligibility criteria

{{tbl.kriteria}} lists the inclusion and exclusion criteria. Each excluded record was given one code. [TULIS: explain which criterion caused the most doubt and how it was resolved.]

**{{tbl.kriteria}}.** Inclusion and exclusion criteria

{{tabel.kriteria}}

### 3.4 Screening

The search returned {{n_ditemukan}} records. After {{n_duplikat}} duplicates and {{n_kriteria_awal}} records outside the year, language, or document type limits were removed, {{n_disaring}} records were screened by title and abstract, and {{n_keluar_judul}} of them were excluded ({{gbr.prisma}}). [TULIS: who screened, how many people, how disagreements were resolved, and kappa if available. If the blind test has been completed, report buta_n, buta_sama, and buta_kappa; if not, say so.]

![{{gbr.prisma}}. Study selection, following PRISMA 2020 with an added bibliometric mapping stage](gambar:prisma)

Full texts were sought for {{n_dicari}} documents. Of these, {{n_tak_dapat}} could not be obtained, {{n_dinilai}} were assessed for eligibility, {{n_keluar_penuh}} were excluded, and {{n_masuk}} entered the content review. [TULIS: where the full texts came from and how this affects how representative the studies are.]

### 3.5 Bibliometric analysis

Documents were grouped by bibliographic coupling [@Aaf67c0] with cosine weights and the Louvain algorithm [@A771f54]. The keyword map uses the co-occurrence of {{n_kata}} keywords that appear in at least {{min_kata}} documents. [TULIS: name bibliometrix (A01b2c1) with {{versi_bibliometrix}} and VOSviewer Online (Ab235e0) only if their results are used. For VOSviewer, state that the layout comes from VOSviewer and the clusters from the Louvain algorithm above. Also explain where the keywords come from and how synonyms were merged.] {{tbl.pengaturan}} lists the settings of each analysis.

**{{tbl.pengaturan}}.** Analysis settings

{{tabel.pengaturan}}

<!-- lensa -->
Theme lenses were used to test the gaps. A lens is a word pattern that marks whether the title, abstract, or keywords of a document mention a given theme. Overlaps between lenses were compared with the number expected if the two themes were unrelated. The full patterns are in Appendix B. [TULIS: why these lenses were chosen, tied to the research questions.]

<!-- /lensa -->
### 3.6 Extraction and quality assessment

[TULIS: the extracted fields and the question each one answers, who extracted them, and the source: {{n_teks}} studies from full text and {{n_abstrak}} from the abstract only.] Each study was assessed on the items in {{tbl.mutu_butir}}: one if met, half if partly met, and zero if not met. Studies scoring below half of the maximum were still reported, but flagged.

**{{tbl.mutu_butir}}.** Quality assessment items

{{tabel.mutu_butir}}

### 3.7 Use of AI

[TULIS: tool and version, stages supported, who checked the output, and how. See the example in metode.md]

## 4. Results

[TULIS: one opening paragraph that gives the order of this section by research question.]

### 4.1 #q1#: development and structure of the field

#### Publications and sources

The corpus holds {{n_dipetakan}} documents published from {{tahun_awal}} to {{tahun_akhir}} in {{n_sumber}} sources, by {{n_penulis}} authors from {{n_negara}} countries. [TULIS: read the pattern in {{gbr.produksi-tahunan}}. Name any incomplete year.]

![{{gbr.produksi-tahunan}}. Documents per year](gambar:produksi-tahunan)

[TULIS: where the field publishes. Read {{gbr.sumber-teratas}} and the Bradford zones in {{gbr.bradford}}: concentrated or scattered, and what that means for searching.]

![{{gbr.sumber-teratas}}. Sources with the most documents](gambar:sumber-teratas)

![{{gbr.bradford}}. Bradford zones](gambar:bradford)

[TULIS: who and from where. Read {{gbr.negara-scp-mcp}} and {{gbr.vosviewer-negara}}; {{persen_lintas_negara}} of documents with a recorded country were written across countries.]

![{{gbr.negara-scp-mcp}}. Country of the first author, by single-country (SCP) and multiple-country (MCP) publications](gambar:negara-scp-mcp)

![{{gbr.vosviewer-negara}}. Country collaboration network, displayed with VOSviewer Online](gambar:vosviewer-negara)

#### Foundational documents and references

[TULIS: read {{tbl.sitasi}}. Which documents are cited most, and what did they contribute to the field?]

[TULIS: compare them with citations inside the corpus in {{gbr.historiograf}}. Which documents really shaped this field, rather than only being cited from outside it?]

**{{tbl.sitasi}}.** Most cited documents

{{tabel.sitasi}}

![{{gbr.historiograf}}. Historiograph of citations within the corpus](gambar:historiograf)

[TULIS: read {{gbr.vosviewer-ko-sitasi}}: which groups of references are shared, and which traditions remain separate.]

![{{gbr.vosviewer-ko-sitasi}}. Reference co-citation network, displayed with VOSviewer Online](gambar:vosviewer-ko-sitasi)

#### Themes and how they shift

[TULIS: read the keyword network in {{gbr.vosviewer-kata}} and the thematic map in {{gbr.peta-tematik}}. Which themes are motor, basic, niche, or emerging?]

![{{gbr.vosviewer-kata}}. Keyword co-occurrence network, displayed with VOSviewer Online](gambar:vosviewer-kata)

![{{gbr.peta-tematik}}. Thematic map](gambar:peta-tematik)

[TULIS: what rises and falls. Connect {{gbr.tren-topik}}, {{gbr.burst}}, and {{gbr.evolusi-tema}}. Take the numbers from celah-bukti.md or the result files.]

![{{gbr.tren-topik}}. Trend topics](gambar:tren-topik)

![{{gbr.burst}}. Keyword bursts by Kleinberg's algorithm](gambar:burst)

![{{gbr.evolusi-tema}}. Thematic evolution across periods](gambar:evolusi-tema)

#### Research clusters

Bibliographic coupling produced {{n_klaster}} clusters ({{tbl.klaster}}) with a modularity of {{modularitas}} and a stability across runs of {{kestabilan}}; {{n_tanpa_klaster}} documents belong to no cluster. [TULIS: what the two values mean. A modularity below 0.3 means that cluster boundaries are blurred and the reading is exploratory.]

**{{tbl.klaster}}.** Document clusters

{{tabel.klaster}}

[TULIS: read {{gbr.vosviewer-dokumen}}. Which clusters lie close together or overlap, which documents bridge them, and which are isolated? Closeness means similar references, not similar quality.]

![{{gbr.vosviewer-dokumen}}. Bibliographic coupling map, displayed with VOSviewer Online. Colours show the clusters in {{tbl.klaster}}, and circle size shows normalised citations](gambar:vosviewer-dokumen)

<!-- klaster -->
**Cluster #c#: {{klaster#c#.nama}}.** [TULIS: synthesis of cluster #c# ({{klaster#c#.n}} documents). What question the cluster shares, what is agreed, and where its studies differ. Compare studies rather than listing them one by one.]

<!-- /klaster -->
### 4.2 Characteristics and quality of the reviewed studies

[TULIS: overview of the {{n_ekstraksi}} studies in {{tbl.studi}}: field, test data, and type of approach. To show the distribution of an extraction column, use tabel.sebaran_columnname.]

**{{tbl.studi}}.** Summary of the reviewed studies

{{tabel.studi}}

The mean quality score of the {{mutu_n}} studies is {{mutu_rata}} out of {{mutu_maks}}, with {{mutu_rendah}} studies below half of the maximum ({{gbr.mutu}}; scores per study in {{tbl.mutu}}, Appendix C). [TULIS: the weakest items and what they mean for confidence in the results that follow.]

![{{gbr.mutu}}. Quality assessment by item](gambar:mutu)

<!-- pertanyaan -->
### 4.#i# #q#: [TULIS: the subject of this question in a few words]

[TULIS: a direct answer to #q# in one or two sentences, then the evidence. Each paragraph covers one pattern, compares several studies, and explains why their results differ. Extraction columns holding numbers or percentages automatically get a figure named rentang-columnname.]

<!-- /pertanyaan -->
### 4.#in# #qn#: evidence for research gaps

<!-- lensa -->
[TULIS: read {{tbl.lensa}} and {{gbr.lensa}}. Which lenses are rare, and which overlaps fall far below expectation? A rare lens is not automatically a gap; name the pairs that have no reason to meet.]

**{{tbl.lensa}}.** Theme lenses and their overlaps

{{tabel.lensa}}

![{{gbr.lensa}}. Overlaps between theme lenses](gambar:lensa)

<!-- /lensa -->
[TULIS: topic pairs in {{tbl.celah}}, empty cells in the cross table, and the results of the rebuttal searches in OpenAlex (tokens cek1, cek2, and so on).]

**{{tbl.celah}}.** Topics rarely studied together

{{tabel.celah}}

## 5. Discussion

### 5.1 Meaning of the findings

[TULIS: the first paragraph answers #qs# in one line of argument without repeating the numbers. The next paragraphs explain why the results look this way, where studies conflict, and how the findings compare with the reviews in {{tbl.tinjauan}}.]

### 5.2 Research gaps and agenda

[TULIS: one introductory paragraph on how the gaps relate. Each gap should build on the one before it.]

**G1. [TULIS: name of the gap].** [TULIS: the gap statement, at least two pieces of evidence of different kinds (map figures, lens overlaps, or full text), the closest existing studies, why the gap matters, and one researchable question.]

**G2. [TULIS: name of the gap].** [TULIS: same structure, and explain how it follows from G1.]

**G3. [TULIS: name of the gap].** [TULIS: same structure, and explain how it follows from G2.]

[TULIS: the research agenda as a numbered list, each item pointing to the gap it addresses.]

### 5.3 Practical implications

[TULIS: what readers should do now, addressed to clearly named groups. Every suggestion must rest on a finding in the Results.]

### 5.4 Limitations

[TULIS: threats in the search (databases, language, missed articles), screening (who decided), content review ({{n_tak_dapat}} full texts not obtained), and bibliometrics. For each, state the direction in which it may affect the conclusions.]

## 6. Conclusion

[TULIS: one paragraph answering #qs# in order, then one on the most pressing gap and what changes once it is answered. No numbers or citations that have not appeared before.]

## Declarations

**Author contributions:** [TULIS: completed by the authors]

**Funding:** [TULIS: completed by the authors]

**Competing interests:** [TULIS: completed by the authors]

**Data availability:** [TULIS: where the corpus, screening sheet, extraction matrix, and scripts can be accessed]

**Use of AI:** See Section 3.7. [TULIS: the authors' statement of responsibility, following the journal's policy]

## Appendices

### Appendix A. Queries for each database

{{tbl.kueri}} gives equivalent queries for other databases. Only those in {{tbl.pencarian}} were actually run.

**{{tbl.kueri}}.** Queries for each database

{{tabel.kueri}}

<!-- lensa -->
### Appendix B. Theme lens patterns

The patterns in {{tbl.pola}} were matched without regard to case.

**{{tbl.pola}}.** Word pattern of each lens

{{tabel.pola_lensa}}

<!-- /lensa -->
### Appendix C. Quality assessment of each study

An asterisk (*) in {{tbl.mutu}} marks a score below half of the maximum.

**{{tbl.mutu}}.** Quality score of each study

{{tabel.mutu}}

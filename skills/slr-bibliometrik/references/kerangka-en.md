# [TULIS: title naming the topic, "a bibliometric and systematic literature review", and the years]

## Abstract

[TULIS: background, aim, methods, results, conclusion, at most 250 words. Numbers through tokens only.]

**Keywords:** [TULIS: 4 to 6 keywords]

## 1. Introduction

[TULIS: the problem and why it matters, with citations]

[TULIS: earlier reviews on this topic and what they left unanswered. If none is in the corpus, search first and add them with rujuk]

[TULIS: research questions from the protocol]

## 2. Methods

### 2.1 Design

This study combines bibliometric analysis with a systematic review [@Ad5ed2a]. Reporting draws on PRISMA 2020 [@A32b3bf].

### 2.2 Search

We searched {{basis_data}} (Table 1). The search returned {{n_ditemukan}} records; {{n_duplikat}} duplicates and {{n_kriteria_awal}} records outside the year, language, or document type criteria were removed.

**Table 1.** Search strategy

{{tabel.pencarian}}

### 2.3 Screening

[TULIS: inclusion and exclusion criteria from the protocol, who screened, and how disagreements were resolved]

Titles and abstracts of {{n_disaring}} records were screened and {{n_keluar_judul}} were excluded (Figure 1).

![Figure 1. Selection flow, following the PRISMA 2020 order with an added bibliometric mapping stage](prisma.svg)

### 2.4 Bibliometric analysis

Documents were grouped by bibliographic coupling [@Aaf67c0] with cosine weights and the Louvain algorithm [@A771f54] at resolution {{resolusi}}. Modularity was {{modularitas}} and agreement across repeated runs was {{kestabilan}}. The theme map uses the co-occurrence of {{n_kata}} keywords that appear in at least {{min_kata}} documents. [TULIS: name VOSviewer Online or bibliometrix only if their output is actually used, citing Ab235e0 or A01b2c1 and the version]

### 2.5 Content analysis

[TULIS: how articles were selected, which fields were extracted, and whether from full text or abstracts only]

### 2.6 Use of AI

[TULIS: tool and version, stages assisted, who checked, and how. See the example in metode.md]

## 3. Results

### 3.1 Development of the field

The corpus holds {{n_dipetakan}} documents published from {{tahun_awal}} to {{tahun_akhir}} in {{n_sumber}} sources by {{n_penulis}} authors. [TULIS: read the pattern in Figure 2]

![Figure 2. Documents per year](peta/gambar-1-tahun.svg)

**Table 2.** Most cited documents

{{tabel.sitasi}}

### 3.2 Themes

[TULIS: read the theme map, including rising and declining topics]

![Figure 3. Keyword groups](peta/gambar-4-kata-kunci.svg)

![Figure 4. Thematic map](peta/gambar-5-tematik.svg)

### 3.3 Research clusters

**Table 3.** Document clusters

{{tabel.klaster}}

<!-- klaster -->
#### Cluster #c#: {{klaster#c#.nama}}

[TULIS: synthesis of cluster #c# ({{klaster#c#.n}} documents). Compare findings across studies, do not list them one by one]

<!-- /klaster -->
### 3.4 Findings from the content analysis

[TULIS: answer each research question from the extraction matrix]

**Table 4.** Summary of studies

{{tabel.studi}}

## 4. Discussion

### 4.1 What the findings mean

[TULIS: what is agreed, what conflicts, and why]

### 4.2 Research gaps and agenda

[TULIS: each gap states the claim, the numeric evidence, the closest documents, why it matters, and a researchable question]

**Table 5.** Topics rarely studied together

{{tabel.celah}}

### 4.3 Limitations

[TULIS: databases not searched, number of reviewers, full texts not obtained, and limits of bibliometrics]

## 5. Conclusion

[TULIS: direct answers to the research questions]

## Declarations

[TULIS: author contributions, funding, competing interests, data availability. To be filled in by the authors]

# 03 — Novelty and Literature Audit (Stage 4)

Date: 2026-12-11. **Scope warning:** this audit rests on 4 focused web searches. Many entries are from search snippets. They are marked **[snippet]** and must be checked against the full text before they are cited in the manuscript. Authors and DOIs are given only where a source showed them. This is not a systematic review.

## 1. Key prior work

| # | Work | Venue / ID | Inputs → target | Relevance / difference from PhytoQ | Verification |
|---|---|---|---|---|---|
| 1 | Anderegg & McDonald (2026), SympAtique data descriptor | Sci. Data, 10.1038/s41597-026-06567-y | Leaf RGB time series → lesion monitoring dataset | **Source of PhytoQ's data.** The dataset paper describes monitoring, not forecasting. Must check whether it includes a forecasting benchmark. | Not read (login) |
| 2 | In-field leaf image time series, STB and rusts (2024) | Plant Methods, 10.1186/s13007-024-01290-4 | Leaf image sequences → lesion tracking, expansion dynamics | Closest methodological ancestor (likely the same ETH pipeline). Monitoring and characterisation, **no forecasting**. | [snippet] |
| 3 | Zenkl, McDonald, Walter, Anderegg (2025) | Comput. Electron. Agric. | Leaf images → pycnidia/pustule keypoints, segmentation | Produces the kind of segmentation PhytoQ's labels depend on. Detection only. | [snippet] |
| 4 | Anderegg et al. (2023) | Plant Phenomics, PMC10287056 | Canopy image time series → chlorosis/necrosis dynamics | Canopy level, separates disease from senescence. | [snippet] |
| 5 | Anderegg et al. (2019) | Front. Plant Sci. 10.3389/fpls.2019.01355 | Spectral-temporal reflectance → STB severity | Detection or quantification, not leaf-level forecasting. | [snippet] |
| 6 | ShIFT model (Luxembourg) | J. Plant Dis. Prot., 10.1007/s41348-021-00554-8 | Weather (rain, temperature) → STB threshold timing; 52 field trials, external validation 2017–19 | **Weather-only STB forecasting is mature.** PhytoQ's weather branch must be compared to this kind of rule. | [snippet] |
| 7 | Chaloner et al. (2019) mechanistic STB risk | PMC6553599 | Temperature and wetness → risk | Mechanistic weather baseline. | [snippet] |
| 8 | Jørgensen et al. (2020) Nordic/Baltic validation | Eur. J. Plant Pathol., 10.1007/s10658-021-02235-6 | Humidity, rain, leaf wetness → risk | Weather forecasting validated across countries. | [snippet] |
| 9 | El Jarroudi et al. (2022) | J. Fungi 8:1119 | Weather plus lower-leaf severity → upper-leaf risk | **Uses current disease state plus weather to forecast later disease.** Conceptually close to PhytoQ, at plot level. | [snippet] |
| 10 | Xu & Wang (2025) wheat image + environment fusion | Front. Plant Sci. 10.3389/fpls.2025.1608515 | Images + sensors → pest/disease **recognition** | RGB + environment fusion already exists for wheat. Recognition, not forecasting. | [snippet] |
| 11 | Rice blast multimodal forecasting preprint | arXiv 2611.33237 | Multimodal → onset 5–10 days ahead | Different crop. Preprint. Shows multimodal early warning is an active area. | [snippet], unreviewed |
| 12 | QSAN quantum self-attention network | arXiv 2207.07563 | MNIST | Quantum self-attention is established in principle. Not used on plants. | [snippet] |
| 13 | Hybrid ResNet18 + variational quantum classifier for rice disease (2025) | via Scopus record | Images → class | Hybrid quantum on plant images already exists. No attention, no forecasting. | [snippet] |
| 14 | Quantum kernel alignment for plant pathology (arXiv 2605.20413, 2026) | arXiv | Embeddings → class | Quantum ML on plant data, small-data setting. | [snippet] |
| 15 | Zhu et al. (2026) stem rust pre-symptomatic hyperspectral | Front. Plant Sci. 10.3389/fpls.2026.1873364 | Hyperspectral, inoculated vs control → class at DPI 4–9 | A genuine pre-symptomatic study (inoculation-based). Shows what "pre-symptomatic" requires, which PhytoQ lacks. | Read |

## 2. Answers to the required questions

1. **Has the same wheat forecasting problem been studied?** Weather-driven STB forecasting at plot or regional level: yes, extensively (6–9). Leaf-level forecasting of first lesion onset from the leaf's own RGB image sequence: **not found** in this search. Closest are ETH's monitoring work (2–4) and El Jarroudi (9).
2. **RGB + weather already investigated?** Yes, for *recognition* (10) and for forecasting in other crops (11). Not found for leaf-level wheat lesion-onset forecasting.
3. **Quantum attention on similar tasks?** Quantum self-attention exists (12). Hybrid quantum models on plant images exist (13, 14). Quantum attention for crop-disease *forecasting* was **not found**. Novelty in that narrow sense is mainly a combination of known parts, not a new method.
4. **What is genuinely different about PhytoQ?** (a) Leaf-level onset forecasting on a public longitudinal dataset, with censoring-aware labels and plot-grouped evaluation. (b) A documented, honest benchmark of modalities (image vs weather vs date). (c) A controlled audit of a small quantum attention block against matched classical baselines.
5. **Is the quantum part a contribution or just another model?** On current evidence it is **an additional model**. Earlier audits found near-uniform attention weights, ineffective parameters, and no advantage over the strongest classical baselines. This is re-checked in Stage 5. A *negative, well-controlled* quantum result is a legitimate but minor contribution.
6. **Useful if the quantum model loses?** Yes, provided the paper's centre is the forecasting benchmark: task definition, leakage controls, baselines, and the date-confounding analysis. The quantum result then becomes a secondary, honestly reported finding.

## 3. Claim-versus-evidence table

| Candidate claim | Supporting comparison | Status |
|---|---|---|
| "Pre-symptomatic infection detection" | None. No infection labels exist. | **DROP** |
| "First leaf-level RGB lesion-onset forecasting benchmark on SympAtique" | Search found no prior forecasting on this dataset. Must check ref 1's full text and run a Scholar search for "SympAtique". | PROVISIONAL |
| "Images add value beyond weather/date" | Requires date-only and weather-only baselines plus leave-one-year-out testing (Stage 6) | UNTESTED under the strengthened design |
| "Multimodal fusion improves forecasting" | Same as above | UNTESTED |
| "Quantum attention improves performance" | Prior results: not better than the strongest classical baselines | **NOT SUPPORTED**. Do not claim. |
| "Quantum attention performs comparably" | TOST at some horizons only, with limited scope | WEAK. Restate as "no evidence of difference within margin X under conditions Y" (Stage 8). |
| "Novel quantum attention architecture" | QSAN and others predate it | **DROP** |

## 4. Venue implication (preliminary)

The defensible core is agricultural ML and phenotyping. An IEEE TQE (quantum engineering) submission would need a substantive quantum contribution, which current evidence does not provide. Plant Methods, Plant Phenomics, Computers and Electronics in Agriculture, or Smart Agricultural Technology fit better. The final call comes in Stage 10.

## 5. Follow-up searches still needed

Google Scholar for: "SympAtique" citations; "lesion onset" + "time-to-event" + wheat; "survival analysis plant disease images"; recent (2024–26) quantum ML agriculture reviews.

## Sources
- https://link.springer.com/article/10.1186/s13007-024-01290-4
- https://pmc.ncbi.nlm.nih.gov/articles/PMC10287056/
- https://www.frontiersin.org/articles/10.3389/fpls.2019.01355/pdf
- https://link.springer.com/article/10.1007/s41348-021-00554-8
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6553599/
- https://link.springer.com/article/10.1007/s10658-021-02235-6
- https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9697917/
- https://www.frontiersin.org/articles/10.3389/fpls.2025.1608515/full
- https://arxiv.org/pdf/2611.33237
- https://arxiv.org/pdf/2207.07563
- https://discover.unhas.ac.id/publications/pub_scopus_105032963967
- https://arxiv.org/html/2605.20413
- https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2026.1873364/full

# 02 — Public Wheat Dataset Investigation (Stage 2)

Date: 2026-12-11. Status: **PARTIAL**. The search was limited, and one search was blocked by a content filter. Each entry states how far it was verified.

## 2.1 ETH SympAtique (ETH 739194)

- Citation as recorded in the repo README: Anderegg & McDonald (2026), *Scientific Data*, DOI 10.1038/s41597-026-06567-y. Dataset DOI 10.3929/ethz-b-000739194, CC BY 4.0.
- A search snippet describes it as about 1,032 leaf time series with developing Septoria tritici blotch (STB), 15 genotypes, built mainly to monitor lesion expansion. The repo holds 1,029 leaves. **The article page could not be read (login redirect)**, so the inoculation protocol, inoculum and dates are NOT VERIFIED.
- Verified from repo data: plot-level inoculation and fungicide factors exist. Non-inoculated plots still reach 100% lesion detection (doc 01 §3). There is no molecular confirmation, no per-leaf infection date and no confirmed-negative leaves.
- "Healthy" = **A. visually symptom-free (automated)**.
- Verdict: **UNSUITABLE for infection detection. VERIFIED suitable for visible-lesion forecasting.** The inoculation factor could serve as a treatment covariate or stratum. It must not be used as an infection label.

## 2.2 Candidate datasets

| Dataset | Wheat | Longitudinal | Asymptomatic samples | Infection confirmation | Negative controls | RGB | Weather | Downloadable | Research suitability |
|---|---|---|---|---|---|---|---|---|---|
| ETH SympAtique 10.3929/ethz-b-000739194 | VERIFIED | VERIFIED (≈daily) | Only "pre-first-lesion" images (visual) | NOT VERIFIED (none in data) | UNSUITABLE (non-inoculated plots also get lesions) | VERIFIED | VERIFIED (site-level) | VERIFIED (already used) | Lesion forecasting: yes. Infection: **UNSUITABLE** |
| Fedotov et al. wheat stem rust hyperspectral (described in Front. Plant Sci. 2025, 10.3389/fpls.2025.1725017; reused by Zhu et al. 2026, 10.3389/fpls.2026.1873364) | VERIFIED (cv. Saratovskaya 74) | VERIFIED (DPI 4–9 daily) | PARTIALLY VERIFIED (DPI 4–5 "appear normal") | Inoculation only. **No qPCR reported** (as read) | VERIFIED: 6 control pots vs 6 inoculated, 864 images | No (hyperspectral 450–874 nm) | No (growth chamber) | NOT VERIFIED: Zenodo 10.5281/zenodo.24275534 is listed as **Restricted** and shows no files | PARTIALLY VERIFIED. Pot-level n=12, pathogen ≠ STB |
| Anderegg et al. in-field STB spectral–temporal, 10.3929/ethz-b-000370027 (PMC6824235) | VERIFIED (per snippet) | Yes (5 dates, 16–42 dai) | NOT VERIFIED | Inoculation (field) | NOT VERIFIED | Hyperspectral canopy | NOT VERIFIED | NOT VERIFIED | Not investigated in depth |
| FIP 1.0 (GigaScience 2025, 10.1093/gigascience/giaf051) | VERIFIED | Yes (plot-level, 6 yrs) | No | No | No | Yes | NOT VERIFIED | Per paper | **UNSUITABLE** for infection labels |
| Dryad 10.5061/dryad.171q4 (ETH 2016 leaf collections) | per snippet | 2 time points | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | — | — | Not investigated |

**Not found:** any public wheat dataset that pairs longitudinal **RGB** leaf images with **molecular (PCR/qPCR) infection status** and confirmed negatives. That absence is a search result, not proof. A follow-up search should cover AgEcon, BBSRC/Rothamsted, INRAE (Data INRAE) and Mendeley Data.

## 2.3 Evidence types

- **Inoculation plus mock controls** (Fedotov). Shows exposure, not established infection in each imaged unit. It is acceptable as a treatment label ("inoculated vs mock") if it is stated that way. Only 12 independent pots, so the effective n is tiny.
- **Inoculated vs non-inoculated field plots** (ETH). Invalid as an infection label because natural inoculum is present.
- **Molecular assays.** None found publicly paired with images.

## 2.4 Implication for Path selection (preview of Stage 3)

- Path A on RGB with confirmed infection: **not currently supportable**. No such data were found.
- An "inoculated vs mock" hyperspectral benchmark is the only near-candidate. It changes the modality (hyperspectral), pathogen (stem rust), and setting (chamber). Its access is restricted, and it rests on pot-level n=12. It also cannot validate the ETH forecasting task.
- **Path B (strengthen the visible-lesion forecasting) is the evidence-supported direction.** The final decision is made in Stage 3.

## Sources
- https://www.nature.com/articles/s41597-026-06567-y (not readable: login redirect)
- https://zenodo.org/records/24275534
- https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2026.1873364/full
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6824235
- https://pmc.ncbi.nlm.nih.gov/articles/PMC12153353/
- https://datadryad.org/dataset/doi:10.5061/dryad.171q4

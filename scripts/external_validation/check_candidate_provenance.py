"""Provenance check for the candidate external-validation data set (Phase A).

Question: is "High-Resolution Leaf Image Sequences with Geometric Alignment for Dynamic
Phenotyping of Foliar Diseases" (Sci. Data 13, 247, 2026) independent of the ETH 739194
cohort that PhytoQ already analyses?

The script reads only public bibliographic metadata (Crossref for the article, DataCite
for the data record) and the repository's tracked, normalised ETH 739194 tables. It
downloads no images and writes one JSON report.

Usage: python scripts/external_validation/check_candidate_provenance.py
Output: docs/external_validation/artifacts/provenance_check.json
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/external_validation/artifacts/provenance_check.json"
ARTICLE_DOI = "10.1038/s41597-026-06567-y"
PHYTOQ_DATA_DOI = "10.3929/ethz-b-000739194"   # data DOI cited in main.tex (anderegg2025)
UA = {"User-Agent": "phytoq-provenance-audit (research script)"}


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main() -> None:
    rep: dict = {"run_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}

    # Article metadata (Crossref, publisher-deposited)
    cr = get_json(f"https://api.crossref.org/works/{ARTICLE_DOI}")["message"]
    refs = cr.get("reference", [])
    data_refs = [r for r in refs if r.get("DOI", "").lower() == PHYTOQ_DATA_DOI]
    rep["article"] = {
        "doi": ARTICLE_DOI,
        "title": cr["title"][0],
        "authors": [f'{a.get("given", "")} {a.get("family", "")}'.strip() for a in cr.get("author", [])],
        "published": "-".join(str(x) for x in cr["published"]["date-parts"][0]),
        "journal": cr["container-title"][0], "volume": cr.get("volume"), "article_number": cr.get("article-number"),
        "licence": sorted({l["URL"] for l in cr.get("license", [])}),
        "n_references": len(refs),
        "cites_phytoq_data_doi": bool(data_refs),
        "phytoq_data_doi_reference": data_refs[0].get("unstructured") if data_refs else None,
        "other_dois_of_same_programme": sorted(
            r["DOI"] for r in refs if "DOI" in r and re.search(r"s13007-024-01290-4|plantphenomics\.0053", r["DOI"])),
    }

    # Data record metadata (DataCite, ETH Research Collection)
    dc = get_json(f"https://api.datacite.org/dois/{PHYTOQ_DATA_DOI}")["data"]["attributes"]
    rep["data_record"] = {
        "doi": PHYTOQ_DATA_DOI, "title": dc["titles"][0]["title"],
        "creators": [c["name"] for c in dc["creators"]], "publisher": dc["publisher"],
        "issued": next((d["date"] for d in dc.get("dates", []) if d["dateType"] == "Issued"), None),
        "licence": sorted({r.get("rightsIdentifier") for r in dc.get("rightsList", [])}),
        "formats": dc.get("formats"),
    }

    # The cohort PhytoQ already uses (tracked, normalised copy of the same release)
    obs_p = ROOT / "data/processed/metadata/eth_739194_leaf_observations_normalized.csv"
    obs = pd.read_csv(obs_p)
    rep["phytoq_cohort"] = {
        "source_table": obs_p.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(obs_p.read_bytes()).hexdigest(),
        "observations": int(len(obs)), "leaves": int(obs["leaf_UID"].nunique()),
        "plots": int(obs["plot_UID"].nunique()), "years": sorted(int(y) for y in obs["year"].unique()),
        "genotypes": int(obs["genotype_name"].nunique()), "treatments": sorted(obs["treatment"].astype(str).unique()),
        "first_date": str(obs["date"].min()), "last_date": str(obs["date"].max()),
    }
    main_tex = (ROOT / "paper/ieee_latex/main.tex").read_text(encoding="utf-8")
    rep["manuscript"] = {
        "cites_article_doi": ARTICLE_DOI in main_tex,
        "cites_data_doi": PHYTOQ_DATA_DOI in main_tex,
    }

    same = rep["article"]["cites_phytoq_data_doi"] and rep["manuscript"]["cites_data_doi"]
    rep["classification"] = ("4. Same underlying cohort" if same else "5. Independence cannot be established")
    rep["reason"] = ("The candidate article's data record is the DOI from which PhytoQ's data were taken; "
                     "the article is the descriptor of the data set PhytoQ already analyses." if same else
                     "The article does not cite the PhytoQ data DOI; manual review needed.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("classification", "reason")}, indent=2))
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()

"""Validate paper/ieee_latex/main.tex and main.pdf against the G10 manuscript and the IEEE template (docs 28R, 29). Read-only.

1. Forward number check: reuses the computations of check_manuscript_numbers_g10.py unchanged. Each of its checks is a
   value recomputed from saved outputs. Every number in a check must appear, in order, within a single LaTeX table row
   or paragraph.
2. Reverse number check: every number in the LaTeX body must also occur in the G10 manuscript. Exceptions are listed with
   their source.
3. Template and format checks:
   - abstract (150-250 words, one paragraph, no abbreviations, citations or equations);
   - index terms (alphabetical);
   - abstract and index terms placed before \\maketitle;
   - \\EOD last;
   - every \\cite defined and every \\bibitem cited;
   - figures and tables numbered in order of first citation;
   - class files unchanged;
   - PDF page count, page size and font embedding;
   - restricted terms (with context) and the nine scientific boundaries.
Writes paper/ieee_latex/validation_report.json.
"""
from pathlib import Path
import json, re, subprocess, hashlib, sys

ROOT = Path(__file__).resolve().parents[2]
L = ROOT / "paper/ieee_latex"; TEX = (L / "main.tex").read_text(encoding="utf-8")
G10 = (ROOT / "paper/PHYTOQ_MANUSCRIPT_DRAFT.md").read_text(encoding="utf-8")
res = {}

# ---------- run the G10 check computations (no writes) and collect the expected strings
src_path = ROOT / "scripts/recovery_v2/check_manuscript_numbers_g10.py"
src = src_path.read_text(encoding="utf-8").split("# ---------------- figures, references, terms")[0]
ns = {"__file__": str(src_path), "__name__": "g10check"}
exec(compile(src, str(src_path), "exec"), ns)
g10_checks = ns["checks"]

# ---------- normalise LaTeX to plain text units (paragraphs and table rows)
body = TEX.split(r"\maketitle")[1].split("%BIB-START")[0]
front = TEX.split(r"\begin{abstract}")[1].split(r"\end{abstract}")[0]
def plain(t):
    t = re.sub(r"(?m)(?<!\\)%.*$", "", t)
    for a, b in [(r"$-$", "−"), (r"{,}", ","), (r"\%", "%"), (r"\newline", " "), ("---", "—"), ("--", "–"), (r"\geq", "≥"), (r"\leq", "≤"),
                 (r"\rightarrow", "→"), (r"\pm", "±"), (r"\times", "×"), (r"\Delta", "Δ"), (r"\_", "_"), ("~", " ")]:
        t = t.replace(a, b)
    t = re.sub(r"\\(cite|ref|label|eqref)\{[^}]*\}", " ", t)
    t = re.sub(r"\\begin\{tabular\}\{(?:[^{}]|\{[^{}]*\})*\}", " ", t)
    t = re.sub(r"\\multicolumn\{\d+\}\{(?:[^{}]|\{[^{}]*\})*\}", " ", t)
    t = re.sub(r"\\(setlength\{\\tabcolsep\}\{[^}]*\}|Figure\[[^]]*\]\([^)]*\)\[[^]]*\]\{[^}]*\})", " ", t)
    t = re.sub(r"(?<![\w.])-(?=\d)", "−", t)  # minus typed inside math
    t = re.sub(r"\\[a-zA-Z]+\*?", " ", t)
    t = t.replace("$", " ").replace("{", " ").replace("}", " ").replace("&", " | ")
    return re.sub(r"[ \t]+", " ", t)
units = []
for para in re.split(r"\n\s*\n", body):
    if "tabular" in para:
        units += [plain(r) for r in para.split("\\\\")]
    else:
        units.append(plain(para))
units.append(plain(front))
NUM = re.compile(r"(?<![\w.])[−+]?\d[\d,]*(?:\.\d+)?%?")
def nums(t): return [n.lstrip("+").rstrip("%").rstrip(",") for n in NUM.findall(t)]
def contains_in_order(unit_nums, want):
    it = iter(unit_nums); return all(any(w == u for u in it) for w in want)
fwd = []
for name, text, ok_in_g10 in g10_checks:
    want = nums(text.replace("−", "−"))
    found = any(contains_in_order(nums(u), want) for u in units)
    fwd.append(dict(check=name, numbers=want, in_g10=ok_in_g10, in_latex=found))
res["forward"] = dict(n=len(fwd), n_in_latex=sum(f["in_latex"] for f in fwd), failed=[f for f in fwd if not f["in_latex"]])

# ---------- reverse: numbers in the LaTeX body must occur in G10
g10_nums = set(nums(G10.replace("-", "−").replace("–", " ").replace("≥", " ")) + nums(G10))
ALLOWED = {  # number: source (not in the G10 prose, but taken from the G10 figures or required by the template)
    "173": "Fig. 1 caption: 2023 event count, shown in the G10 Fig. 1 panel title (source CSV)",
    "283": "Fig. 1 caption: 2024 event count, shown in the G10 Fig. 1 panel title (source CSV)",
    "0.05": "Fig. 2/3 captions: Holm p < 0.05 marker rule, from the G10 Fig. 2/3 image text",
    "10": "Fig. 5 description: 10 equal-count bins (G10 Fig. 4 caption)",
}
# values added by the final audit (doc 32), each verified against its saved source here
import pandas as _pd
_bm = _pd.read_csv(ROOT / "runs/recovery_v2/stageC/stageC_binary_metrics.csv")
_g = lambda cs, k: _bm[(_bm.family == "main") & (_bm.model == "B1_tv") & (_bm.covset == cs) & (_bm.protocol == "grouped_cv") & (_bm.horizon == k)]["nb_t0.4"].iloc[0]
_nb = {"cal H3": f"{_g('cal',3):.3f}", "R H3": f"{_g('R',3):.3f}", "R H5": f"{_g('R',5):.3f}".replace("-", "−"), "R H7": f"{_g('R',7):.3f}".replace("-", "−")}
_nb_cols = [c for c in _bm.columns if c.startswith("nb_t")]
res["net_benefit_check"] = dict(values=_nb, found_in_order=any(contains_in_order(nums(u), list(_nb.values())) for u in units),
    thresholds_saved=[c[4:] for c in _nb_cols])
_test = (ROOT / "tests/recovery_v2/test_quantum_surv.py").read_text(encoding="utf-8")
res["pennylane_tolerance_check"] = "atol=1e-12" in _test and "pennylane" in _test
for n, src in {"0.082": "net benefit R H3 t=0.4 (stageC_binary_metrics.csv)", "−0.027": "net benefit R H7 t=0.4 (same)",
               "0.2": "net-benefit threshold range start (nb_t0.2)", "0.4": "net-benefit threshold (nb_t0.4)", "0.6": "net-benefit threshold range end (nb_t0.6)",
               "−12": "10^-12 PennyLane agreement tolerance (tests/recovery_v2/test_quantum_surv.py)"}.items():
    ALLOWED[n] = src
rev = sorted({n for u in units for n in nums(u)} - g10_nums - set(ALLOWED))
res["reverse"] = dict(numbers_not_in_g10=rev, allowed_exceptions=ALLOWED)

# ---------- abstract, keywords, front matter, structure
abs_txt = re.sub(r"\s+", " ", plain(front)).strip()
words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9,.\-–%]*", abs_txt))
abbrev = sorted(set(re.findall(r"\b[A-Z]{2,}\b", abs_txt)))
kw = [k.strip() for k in TEX.split(r"\begin{keywords}")[1].split(r"\end{keywords}")[0].strip().split(",")]
pos = {k: TEX.find(k) for k in (r"\begin{abstract}", r"\begin{keywords}", r"\maketitle", r"\EOD", r"\end{document}")}
res["front_matter"] = dict(abstract_words=words, abstract_150_250=150 <= words <= 250, abstract_one_paragraph="\n\n" not in front.strip(),
    abstract_abbreviations=abbrev, abstract_has_cite=r"\cite" in front, abstract_has_display_math=r"\begin{equation" in front,
    keywords=kw, keywords_alphabetical=[k.lower() for k in kw] == sorted(k.lower() for k in kw),
    abstract_keywords_before_maketitle=pos[r"\begin{abstract}"] < pos[r"\maketitle"] and pos[r"\begin{keywords}"] < pos[r"\maketitle"],
    EOD_before_end_document=0 < pos[r"\EOD"] < pos[r"\end{document}"], titlepgskip=r"\titlepgskip=-15pt" in TEX,
    markboth=r"\markboth" in TEX, PARstart=r"\PARstart" in TEX)
pre = TEX.split(r"\begin{document}")[0]
res["preamble_packages"] = re.findall(r"\\usepackage\{([^}]*)\}", pre)
res["forbidden_commands_in_source"] = {c: TEX.count(c) for c in (r"\fontsize", r"\small", r"\footnotesize", r"\scriptsize", r"\vspace*", r"\enlargethispage", "hyperref", "eqnarray", r"\resizebox")}
cites = []
for grp in re.findall(r"\\cite\{([^}]*)\}", TEX.split("%BIB-START")[0]):
    cites += [c.strip() for c in grp.split(",")]
bibs = re.findall(r"\\bibitem\{([^}]*)\}", TEX)
order = list(dict.fromkeys(cites))
res["references"] = dict(n_bibitems=len(bibs), undefined=sorted(set(cites) - set(bibs)), uncited=sorted(set(bibs) - set(cites)), bib_in_citation_order=bibs == order)
aux = (L / "main.aux").read_text(encoding="utf-8")
lab = dict(re.findall(r"\\newlabel\{((?:fig|tab):[^}]*)\}\{\{([^}]*)\}", aux))
first = {}
for m in re.finditer(r"\\ref\{((?:fig|tab):[^}]*)\}", TEX):
    first.setdefault(m.group(1), m.start())
def in_order(prefix):
    ks = sorted([k for k in first if k.startswith(prefix)], key=first.get)
    return [(k, lab.get(k)) for k in ks], [int(lab[k]) for k in ks] == list(range(1, len(ks) + 1))
res["figure_order"], res["figures_in_citation_order"] = in_order("fig:")
res["table_order"], res["tables_in_citation_order"] = in_order("tab:")

# ---------- class files and PDF
sums = {}
for line in (L / "TEMPLATE_FILES_SHA256.txt").read_text().splitlines():
    h, f = line.split(" *")
    sums[f] = h == hashlib.sha256((L / f).read_bytes()).hexdigest()
res["template_files_unchanged"] = sums
info = subprocess.run(["pdfinfo", str(L / "main.pdf")], capture_output=True, text=True).stdout
res["pdf_pages"] = int(re.search(r"Pages:\s+(\d+)", info).group(1)); res["pdf_page_size"] = re.search(r"Page size:\s+(.*)", info).group(1)
fonts = subprocess.run(["pdffonts", str(L / "main.pdf")], capture_output=True, text=True).stdout.splitlines()[2:]
res["pdf_fonts_not_embedded"] = [f for f in fonts if f.split()[-5] != "yes"]
log = (L / "main.log").read_text(encoding="latin-1")
res["log"] = dict(errors=len(re.findall(r"^!", log, flags=re.M)), undefined_refs=bool(re.search(r"There were undefined", log)),
                  overfull_content=[l for l in log.splitlines() if l.startswith("Overfull") and "output is active" not in l])

# ---------- restricted terms (with context) and boundaries
full = plain(TEX.split(r"\begin{document}")[1].split("%BIB-START")[0])
terms = {}
for t in ["pre-symptomatic", "early warning", "early-warning", "quantum advantage", "external validation", "infection", "forecast", "first visible", "symptom-free", "lesion-free", "onset", "significant"]:
    terms[t] = [full[max(0, m.start() - 70): m.end() + 50].replace("\n", " ") for m in re.finditer(t, full, flags=re.I)]
res["restricted_terms"] = terms
B = {
 "outcome definition": "first segmenter-counted lesion object",
 "not infection onset": "not infection onset",
 "not pre-symptomatic": "not evidence of pre-symptomatic",
 "RGB not independent early warning": "rather than with early warning",
 "forecasting not demonstrated": "Forward forecasting within a season was not established",
 "heading inconclusive / 40.4%": "40.4%",
 "no quantum advantage": "No quantum advantage is claimed",
 "cross-season not established": "cross-season transfer failed",
 "R retrospective": "retrospective, within-season description",
}
res["boundaries_present"] = {k: (v in full or v in abs_txt) for k, v in B.items()}

out = L / "validation_report.json"; out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
summary = {k: res[k] for k in ("pdf_pages", "pdf_page_size", "figures_in_citation_order", "tables_in_citation_order", "template_files_unchanged", "boundaries_present", "references")}
summary["forward"] = {"n": res["forward"]["n"], "n_in_latex": res["forward"]["n_in_latex"], "failed": [f["check"] for f in res["forward"]["failed"]]}
summary["reverse_not_in_g10"] = rev; summary["front_matter"] = res["front_matter"]; summary["log"] = res["log"]
summary["net_benefit_check"] = res["net_benefit_check"]; summary["pennylane_tolerance_check"] = res["pennylane_tolerance_check"]; summary["fonts_not_embedded"] = res["pdf_fonts_not_embedded"]; summary["restricted_term_counts"] = {k: len(v) for k, v in terms.items()}
print(json.dumps(summary, indent=1, ensure_ascii=False))

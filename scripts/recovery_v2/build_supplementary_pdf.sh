#!/usr/bin/env bash
# Build the submission PDF of the supplement from paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md
#
# The Markdown is the source of truth; this script only renders it. The sed pass
# converts the handful of glyphs that Latin Modern lacks in text mode (lambda, nu,
# >=, epsilon, theta, pi, partial) into inline maths, so no character silently drops out of the PDF.
#
# Requires: pandoc, xelatex (MiKTeX or TeX Live).
# Usage: bash scripts/recovery_v2/build_supplementary_pdf.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC="$ROOT/paper/PHYTOQ_SUPPLEMENTARY_DRAFT.md"
OUT="$ROOT/paper/ieee_latex/supplementary.pdf"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

sed -e 's/λ_cov/$\\lambda_{\\mathrm{cov}}$/g' \
    -e 's/λ_spl/$\\lambda_{\\mathrm{spl}}$/g' \
    -e 's/ν_plot/$\\nu_{\\mathrm{plot}}$/g' \
    -e 's/ν_date/$\\nu_{\\mathrm{date}}$/g' \
    -e 's/λ/$\\lambda$/g' \
    -e 's/≥/$\\geq$/g' \
    -e 's/ε/$\\varepsilon$/g' \
    -e 's/θ/$\\theta$/g' \
    -e 's/π/$\\pi$/g' \
    -e 's/∂/$\\partial$/g' \
    "$SRC" > "$WORK/src.md"

cat > "$WORK/header.tex" <<'EOF'
\usepackage{etoolbox}
\AtBeginEnvironment{longtable}{\tiny\setlength{\tabcolsep}{2.5pt}}
\setlength{\emergencystretch}{3em}
EOF

pandoc "$WORK/src.md" -o "$OUT" \
  --pdf-engine=xelatex \
  --include-in-header="$WORK/header.tex" \
  -V geometry:a4paper,landscape,margin=1.2cm \
  -V colorlinks=true -V linkcolor=blue \
  --resource-path="$ROOT/paper" \
  --toc --toc-depth=2

echo "wrote $OUT"

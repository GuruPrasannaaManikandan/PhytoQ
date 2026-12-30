# PhytoQ — notes for Claude

## The paper lives in Overleaf
* **Master copy:** Overleaf project "PhytoQ Paper", https://www.overleaf.com/project/6b1b90ccb0d4eb0066471322
  (main file `main.tex`). `paper/ieee_latex/main.tex` in this repo must stay identical to it.
* **Standing instruction (2026-12-30):** once the model updates and all pending analysis are finished
  (Stage H quantum-robustness runs, any re-analysis), write the new results into the Overleaf paper.
  Until then, leave the paper as it is. At the end of any modelling or analysis work, remind the user
  that the Overleaf paper still needs updating.
* **How to update it:**
  1. Open the project in the built-in browser. The user signs in to Overleaf themselves.
  2. Check that Overleaf `main.tex` matches the repo copy (the last known SHA-256 prefix is in the newest
     handoff note under `docs/recovery_v2/`).
  3. Edit the live Overleaf document, then make the repo copy identical and record the new hash.
  4. Keep the 12-page budget (page 12 holds the biographies) unless the user says otherwise.
* **Venue:** IEEE Access first, with rigour kept at IEEE TQE level. Ask before changing the template,
  page budget or cover letter.
* Author photos (`paper/ieee_latex/authors/`) are kept out of Git on purpose; they are in Overleaf.

# Mock defence: questions a reviewer or faculty panel will ask, with evidence-backed answers

Practise answering **out loud, without reading**. Then compare your answer with the one below. The evidence pointer tells you where to look if challenged.

## A. Problem framing
**Q1. Is this pre-symptomatic detection?**
No. Labels mark when the dataset's lesion counter first counts a lesion. 59 % of origins already show necrotic pixels below that threshold. We call it *pre-lesion-threshold forecasting*. Only Cohort_B (no necrotic pixels) approximates "no visible symptoms", and even that is visual, not biological (there are no qPCR data).
*Evidence:* manifest n85/placl; manuscript §4.2.

**Q2. Why H3, H5 and H7, and why does PR-AUC rise with the horizon?**
They are practical spray-decision windows. The labels are cumulative, so prevalence rises from 0.37 to 0.78. PR-AUC's chance level equals the prevalence, which is why it rises. ROC-AUC stays at about 0.73–0.79.

**Q3. Where is the IoT data?**
Track A uses station weather, not plot sensors. Public IoT data (AgriDataValue, Lecce) was analysed separately as an isolated secondary check. It is a different crop and site and is never fused with Track A. No hardware was deployed.

## B. Data and leakage
**Q4. How do you know there is no leakage?**
- Plot-grouped splits with zero plot or leaf overlap (verified).
- Weather windows end at t₀ − 1 h, and image frames are ≤ t₀ (both enforced by assertions).
- Mask statistics, IDs and timestamps are blocked by an allow-list assertion.
- Scalers are fit on training data only.
- Thresholds and checkpoints are chosen on validation.
- One latent test-fold fallback exists in the CV code, and we showed it never triggered (0/30 folds).

**Q5. Then why does metadata do so well?**
It is a shortcut built into the design, not leakage. Origins stop at the first lesion, so positives are the last frames of diseased leaves. The observation index and the season therefore predict the label. It is known at t₀, so it is legal, but it is not disease biology. That is why we report it as a negative control and stratify by necrosis.

**Q6. Is weather just a calendar proxy?**
Partly. All leaves share the station weather at a given time. Evidence against it being *only* a calendar: smooth seasonality in metadata does worse than weather in Cohort_B (ROC-AUC 0.645 vs 0.756). Fully separating the two would need within-date contrasts or multi-site data (listed as future work).

## C. Models
**Q7. Did you fine-tune ResNet?**
No. It is a frozen ImageNet feature extractor. The only CNN trained end-to-end is LightLeafCNN (52 k parameters).

**Q8. Why do linear models beat deep ones?**
There are about 1,100 training origins from 44 plots. Deep models overfit quickly: the best epoch is typically 2–5. The strongest signals (series position, colour indices, weather summaries) are nearly linear.

**Q9. Explain your quantum circuit.** (Draw it.)
- 4 qubits. Each feature is encoded as an RX rotation with angle π·tanh(s·x + b).
- Trainable RY and RZ rotations follow, then a CNOT ring.
- The whole layer is repeated twice, re-uploading the data.
- The output is ⟨Z⟩ of each qubit, in [−1, 1].
- It is simulated exactly in PennyLane `default.qubit`, and gradients come from backprop through the simulator.
- 24 parameters per circuit, of which 20 are effective.

**Q10. Why are 8 parameters dead?**
RZ only changes phases. When it is followed only by CNOTs (which permute basis states) and a Z measurement (which only depends on basis probabilities), phases cannot change any output. We verified a gradient below 10⁻⁷.

**Q11. Is E5 really a fair control?**
It is the same architecture with the same 4-token interface. Only the 4→4 map differs. The parameter counts differ by 32 (0.05 %). Wider classical controls (16d, 32d) were also tested. It is "near-matched", not exactly matched, and we say so.

## D. Quantum results
**Q12. So is there any quantum advantage?**
Not on the primary task: equivalent within ±0.05 PR-AUC (TOST) at 4 qubits, Holm p = 1.0 across 12 tests, at 1.7–2.7× the compute. Secondary signals in favour of E6 (Zenodo +0.010; AgriDataValue 1-day +0.14 to +0.18) come from tests that ignore spatial or temporal dependence, reverse at longer horizons, and lose to logistic regression. We report them without claiming advantage.

**Q13. Why didn't the quantum layer help?**
- Attention was uniform (entropy 1.384 vs maximum 1.386), so the Q/K circuit barely matters.
- The quantum block is 0.07 % of parameters and receives about 10⁻³ of the gradient.
- The residual path lets the network bypass it.
- A 2-layer, 4-qubit circuit computes a low-frequency function that tanh networks also represent.

**Q14. Is it a barren plateau?**
No. Barren plateaus grow with qubit count and depth in random circuits. Ours has 4 qubits and 2 layers, and the circuit's own gradients are O(1). The small gradient comes from how the circuit is embedded in the network.

**Q15. What was the "instability"?**
There were no NaNs or crashes. It is seed variance (up to 0.07 PR-AUC) and noisy early stopping on 10 validation plots. On Zenodo, one E6 seed collapsed in 4 of 5 folds. Its exact cause is unknown, so we report it and recommend at least 5 seeds.

**Q16. Would results change on real quantum hardware?**
They would be worse or more costly: shot noise, gate errors, and parameter-shift gradients (2 circuit runs per parameter per step). We make no hardware claims.

## E. Statistics
**Q17. p = 0.857: does that prove equivalence?**
No, absence of evidence is not evidence of absence. TOST does show equivalence within ±0.05, but not within ±0.03.

**Q18. What does your bootstrap not capture?**
Training randomness, because the models are fixed. With 18 test plots, the intervals are wide.

**Q19. Why PR-AUC and ROC-AUC?**
PR-AUC is sensitive to the positive class under imbalance (Saito & Rehmsmeier, 2015) but depends on prevalence. ROC-AUC is prevalence-independent. We report both, always with the prevalence.

## F. Novelty
**Q20. What is new here?**
1. A causal, plot-grouped lesion-emergence forecasting benchmark on SympAtique.
2. Showing that a metadata/position negative control matches all learned models.
3. Showing that necrosis stratification reverses which modality matters (weather).
4. A controlled, equivalence-tested, mechanistically explained null result for simulated VQC attention.

We do not claim a new quantum algorithm or a quantum advantage.

**Q21. Isn't a null result uninteresting?**
Well-controlled nulls prevent false advantage claims. Bowles et al. (2024) found that about 40 % of QML papers claim to beat classical models, yet careful benchmarks mostly disagree. Our diagnostics also explain *why* the null result occurs, which tells future designers what to change.

**Q22. What would you do with three more months?**
- Run ≥ 5 seeds with seed-aware tests.
- Define first-pixel targets.
- Evaluate on FIP 1.0 or other public sites.
- Run within-date weather contrasts.
- Build a hybrid design in which the quantum block cannot be bypassed, with dead parameters removed.
- Run noise-model simulations.

All of this is software-only.

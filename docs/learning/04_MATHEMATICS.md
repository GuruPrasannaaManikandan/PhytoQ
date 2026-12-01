# 04 — Mathematics Behind PhytoQ

1. **Vectors, Matrices & Tensors:**
   - A `14`-day weather window is a matrix $W \in \mathbb{R}^{336 \times 11}$; a batch of $B$ samples is a 3D tensor $\mathcal{W} \in \mathbb{R}^{B \times 336 \times 11}$.
   - An RGB crop is $I \in \mathbb{R}^{B \times 3 \times 96 \times 384}$; ResNet-18 sequence embeddings are $R \in \mathbb{R}^{B \times 4 \times 512}$.
2. **Logistic Function & Binary Cross-Entropy:**
   - $\hat{p} = \sigma(z) = \frac{1}{1 + e^{-z}}$, minimizing $\mathcal{L}_{\text{BCE}} = -[y \log \hat{p} + (1 - y)\log(1 - \hat{p})]$.
3. **Scaled Dot-Product Attention (`src/models/quantum_layers.py:164`):**
   - $\text{Attention}(Q, K, V) = \text{softmax}\!\left(\frac{QK^\top}{\sqrt{d}}\right)V$, where $d = d_{\text{bot}} \in \{4, 6\}$.
4. **Calibration & Discrimination (`src/evaluation/metrics.py`):**
   - **Brier Score:** $\frac{1}{N}\sum_{i=1}^N (\hat{p}_i - y_i)^2$.
   - **ECE:** $\sum_{m=1}^{10} \frac{|B_m|}{N} |\text{acc}(B_m) - \text{conf}(B_m)|$.
5. **Quantum State Vectors & Unitary Gates (`src/models/quantum_layers.py:42`):**
   - An $n$-qubit state $|\psi\rangle \in \mathbb{C}^{2^n}$ evolves via unitary rotations $R_X(\theta) = e^{-i\theta X/2}$, $R_Y(\phi)$, $R_Z(\lambda)$, and entangling `CNOT` gates, returning $\langle Z_i \rangle = \langle \psi | Z_i | \psi \rangle \in [-1, 1]$.
6. **Multiplicity Adjustment:** Holm-Bonferroni controls family-wise error rate across $m = 12$ comparisons via $p_{(k)}^{\text{Holm}} = \max_{j \le k} \min(1, (m - j + 1)p_{(j)})$.

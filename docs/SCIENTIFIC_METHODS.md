# EnzyScope — Scientific Methods & Statistical Standards

## 1. Experimental Replicate Analysis
For every group of replicates measuring a given sample in an assay batch, EnzyScope calculates:

1. **Sample Mean ($\bar{x}$):**
   $$\bar{x} = \frac{1}{n} \sum_{i=1}^{n} x_i$$
2. **Sample Standard Deviation ($s$):**
   $$s = \sqrt{\frac{1}{n - 1} \sum_{i=1}^{n} (x_i - \bar{x})^2} \quad (n \ge 2)$$
3. **Standard Error of the Mean (SEM):**
   $$\text{SEM} = \frac{s}{\sqrt{n}}$$
4. **Confidence Interval (95% CI):**
   Two-tailed Student's t distribution with $\nu = n - 1$ degrees of freedom:
   $$\bar{x} \pm t_{0.975, \nu} \cdot \text{SEM}$$
5. **Coefficient of Variation (CV):**
   $$\text{CV} = \frac{s}{\bar{x}}$$
   *Guardrail:* CV is marked as **unreliable** if $\bar{x} \le 10^{-6}$ or if $\bar{x} < 0$, preventing mathematical instability near zero.

---

## 2. Normalization Procedures
All normalization transformations are auditable and traceable:

- **Raw:** $y = x$
- **Blank Subtracted:** $y = x - \bar{x}_{\text{blank}}$
- **Fold Change over Reference:**
  $$y = \frac{x - \bar{x}_{\text{blank}}}{\bar{x}_{\text{ref}} - \bar{x}_{\text{blank}}}$$
- **Percent of Control:**
  $$y = 100 \times \frac{x - \bar{x}_{\text{blank}}}{\bar{x}_{\text{ref}} - \bar{x}_{\text{blank}}}$$
- **Batch Z-Score:**
  $$z = \frac{x - \bar{x}_{\text{batch}}}{s_{\text{batch}}}$$

---

## 3. Outlier Diagnostics
Outliers are flagged diagnostically for researcher review and are **never deleted automatically**:

- **Tukey's IQR Rule ($n \ge 4$):**
  Flags values $x < Q_1 - 1.5 \times \text{IQR}$ or $x > Q_3 + 1.5 \times \text{IQR}$.
- **Boris Iglewicz & David Hoaglin's Modified Z-Score ($n \ge 3$):**
  $$M_i = \frac{0.6745 \cdot |x_i - \tilde{x}|}{\text{MAD}}$$
  where $\text{MAD} = \text{median}(|x_i - \tilde{x}|)$. Flagged if $M_i > 3.5$.
- **Impact Evaluation:**
  Every flagged diagnostic displays the mean with the outlier, the mean without the outlier, and the percentage shift in estimated candidate performance if excluded.

---

## 4. Candidate Comparisons & Hypothesis Testing
Before executing statistical hypothesis tests, EnzyScope enforces **pre-comparison comparability checks**:
- Identical assay identifier
- Compatible units
- Batch confounding detection (warning if candidate A and B were tested in completely disjoint plates)
- Minimum replicate count verification

When assumptions are satisfied:
- **Welch's Unequal-Variance t-Test:**
  Appropriate for comparing two independent groups without assuming equal variances.
- **Mann-Whitney U Test:**
  Nonparametric rank-sum test for ordinal or non-normally distributed samples.
- **Cohen's $d$ (Effect Size):**
  $$d = \frac{\bar{x}_1 - \bar{x}_2}{s_{\text{pooled}}}, \quad s_{\text{pooled}} = \sqrt{\frac{(n_1 - 1)s_1^2 + (n_2 - 1)s_2^2}{n_1 + n_2 - 2}}$$
- **Cliff's $\delta$ (Nonparametric Effect Size):**
  $$\delta = \frac{\# (x_1 > x_2) - \# (x_1 < x_2)}{n_1 \cdot n_2}$$
- **Multiple Testing Corrections:**
  - Benjamini-Hochberg False Discovery Rate (FDR) with monotonic $q$-value enforcement.
  - Bonferroni family-wise error rate control: $p_{\text{adj}} = \min(1.0, p \times m)$.

---

## 5. Candidate Prioritization Engine
- **Multi-Criteria Normalization:**
  For feature $j$ and candidate $k$:
  $$s_{jk} = \frac{x_{jk} - x_{j,\min}}{x_{j,\max} - x_{j,\min}} \quad (\text{if higher is better})$$
  $$s_{jk} = \frac{x_{j,\max} - x_{jk}}{x_{j,\max} - x_{j,\min}} \quad (\text{if lower is better})$$
- **Composite Score:**
  $$S_k = \sum_{j} w_j \cdot s_{jk} \times 100 \quad \text{where} \quad \sum_j w_j = 1.0$$
- **Uncertainty Propagation:**
  $$\sigma_{S_k} = \sqrt{\sum_j \left(w_j \cdot \frac{\text{SEM}_{jk}}{x_{j,\max} - x_{j,\min}} \times 100\right)^2}$$
- **Strict Invariant on Missing Data:**
  Missing criteria are **never** assigned zero or imputed. Candidates missing required criteria receive `RecommendationCategory.INSUFFICIENT_EVIDENCE` and are excluded from the primary ranking with an explicit explanation.
- **Sensitivity Analysis:**
  Evaluates ranking stability by perturbing weights by $\pm 20\%$ and computing the mean Spearman rank correlation coefficient ($\rho$) and maximum candidate rank displacement.

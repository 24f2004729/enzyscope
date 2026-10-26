# EnzyScope 🔬
### Research-Grade Enzyme Screening, Protein Variant Analysis, and Evidence-Based Candidate Prioritization

[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.14-blue.svg)](https://www.python.org/)
[![Testing](https://img.shields.io/badge/tests-37%20passed-brightgreen.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)]()

EnzyScope is a reproducible, scientific platform for enzyme engineering and biocatalysis research. It manages screening data, validates raw assay measurements, quantifies replicate uncertainty, maps protein mutations in unambiguous coordinate systems, and prioritizes candidates without fabricating evidence or imputing missing biological observations with zero.

---

## 🌟 Core Scientific Capabilities

1. **Strict Scientific Integrity:**
   - **No Zero-Imputation:** If an assay measurement is missing, EnzyScope flags the candidate with an `INSUFFICIENT_EVIDENCE` status rather than fabricating a zero.
   - **Traceable Normalization:** Raw measurements are never overwritten. Every normalization record stores the mathematical formula, blank/reference values used, and resulting units.
   - **Replicate Semantics:** Distinguishes technical repeats from independent biological samples to prevent artificial sample size inflation.
2. **Defensible Statistical Comparisons:**
   - Pre-comparison comparability verification (assay protocol match, unit compatibility, batch confounding detection).
   - Welch's unequal-variance t-test, Mann-Whitney U test, Cohen's $d$, and Cliff's $\delta$ effect sizes.
   - Multiple testing corrections via monotonic Benjamini-Hochberg (FDR) and Bonferroni.
3. **Protein Sequence Analysis (Biopython):**
   - FASTA parser with IUPAC amino-acid symbol verification and SHA-256 sequence checksums.
   - Theoretical descriptors: Molecular Weight, isoelectric point (pI), net charge at pH 7.4, and Kyte-Doolittle hydropathy (GRAVY).
   - Needleman-Wunsch global and Smith-Waterman local pairwise alignments with three distinct identity denominators.
   - Mutation mapping in 1-based biological coordinates with annotation consistency validation.
4. **Protein Structure Analysis:**
   - Native PDB parser extracting C-alpha coordinates, center of mass, radius of gyration ($R_g$), and missing coordinate intervals.
   - Graceful detection of optional external tools (PyMOL, MAFFT, BLAST).
5. **Explainable Candidate Prioritization:**
   - Multi-criteria decision analysis (MCDA) with transparent feature contribution breakdowns.
   - Replicate standard error (SEM) uncertainty propagation.
   - Weight sensitivity analysis ($\pm 20\%$ perturbation Spearman rank correlation).
6. **Reproducible Scientific Reporting:**
   - Automated 16-section audit report generation exportable to Markdown and CSV with cryptographic dataset checksums.

---

## 🛠️ Technology Stack

- **Core Runtime:** Python 3.11, 3.12, 3.14
- **Interface:** Streamlit 1.57
- **Visualization:** Plotly 6.7
- **Scientific Computing:** NumPy 2.4, pandas 3.0, SciPy 1.17, statsmodels 0.15
- **Bioinformatics:** Biopython 1.88
- **Machine Learning:** scikit-learn 1.8
- **Persistence:** SQLite with Write-Ahead Logging (WAL) and foreign keys via SQLAlchemy 2.0
- **Domain Modeling & Security:** Pydantic v2
- **Testing:** pytest 9.1

---

## 🚀 Installation & Setup

### 1. Clone & Enter Repository
```bash
git clone https://github.com/example/enzyscope.git
cd enzyscope
```

### 2. Set Up Virtual Environment (Recommended)
```bash
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux / macOS:
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

---

## 💻 Running the Application

Launch the research dashboard using Streamlit:
```bash
python -m streamlit run enzyscope/app.py
```
Open your browser at `http://localhost:8501`.

---

## 🧪 Automated Testing

Execute the complete 37-test automated verification suite across unit, scientific validation, integration, and security modules:
```bash
python -m pytest tests/
```

Run targeted test categories:
```bash
# Scientific validation benchmarks
python -m pytest tests/scientific_validation/

# End-to-end integration pipeline
python -m pytest tests/integration/

# Security & input sanitization tests
python -m pytest tests/security/

# Unit tests
python -m pytest tests/unit/
```

---

## 📖 Demonstration Workflow (No Lab Equipment Needed)

EnzyScope includes a complete synthetic enzyme screening dataset calibrated to realistic biocatalysis campaigns (*Candida antarctica* Lipase B and *Bacillus subtilis* Esterase A):

1. Launch `python -m streamlit run enzyscope/app.py`.
2. On **Page 1 (Overview & Metrics)**, click **🚀 Load Synthetic Demonstration Dataset**.
3. Explore candidate properties on **Page 2 (Candidate Registry)**.
4. Inspect replicate dot plots, control stability, and outlier diagnostics on **Page 4 (Assay Explorer & QC)**.
5. Align parental and variant sequences on **Page 5 (Sequence Lab & Mutation)**.
6. Evaluate rankings and weight sensitivity on **Page 7 (Candidate Prioritization)**.
7. Generate and download a 16-section reproducible audit report on **Page 8 (Reports & Audit Log)**.

---

## 📂 Documentation Directory

Comprehensive technical and scientific documentation is maintained in the `docs/` folder:
- [Architecture & Design](docs/ARCHITECTURE.md)
- [Scientific Methods & Statistical Formulas](docs/SCIENTIFIC_METHODS.md)
- [Scientific Data Dictionary](docs/DATA_DICTIONARY.md)
- [Security Threat Model & Controls](docs/SECURITY.md)
- [Validation Report & Test Benchmarks](docs/VALIDATION_REPORT.md)
- [Step-by-Step User Guide](docs/USER_GUIDE.md)

---

## ⚠️ Known Limitations & Boundaries

1. **Wet-Lab Validation:** In vitro screening scores and sequence descriptors represent computational evidence only. They do not substitute for physical laboratory validation or scale-up fermentation trials.
2. **Local Deployment:** Configured for single-user workstation or firewalled lab deployment. Not intended for unauthenticated direct public internet exposure.
3. **Optional External Tools:** MAFFT, BLAST+, and PyMOL are detected when available on PATH; when absent, EnzyScope gracefully defaults to native Biopython and pure Python parsing without crashing.

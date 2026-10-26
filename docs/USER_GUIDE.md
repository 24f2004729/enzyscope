# EnzyScope — User Guide & Demonstration Workflow

Welcome to **EnzyScope**. This guide walks you through the step-by-step workflow for screening enzyme candidates, analyzing experimental measurements, mapping mutations, and generating reproducible prioritization reports.

---

## 1. Quick Start Demonstration Workflow (No Lab Equipment Required)

Follow this 5-minute walkthrough to verify the complete system:

### Step 1: Launch the Application
In your terminal, navigate to the project directory and start the Streamlit interface:
```bash
python -m streamlit run enzyscope/app.py
```
Open your browser at `http://localhost:8501`.

### Step 2: Load the Demonstration Dataset
1. On **Page 1 (Overview & Metrics)**, locate the startup banner.
2. Click **🚀 Load Synthetic Demonstration Dataset**.
3. EnzyScope will seed the local SQLite database with:
   - 4 wild-type enzyme candidates (*Candida antarctica* Lipase B, *Bacillus subtilis* Esterase A, *Pseudomonas fluorescens* Lipase, *Geobacillus stearothermophilus* Lipase L1).
   - 3 engineered variants of CalB (W104A, A281E, L278P).
   - 2 screening assays (Esterase hydrolysis rate in $\mu\text{mol/min/mg}$, and apparent $T_m$ in °C).
   - 2 experimental batches with technical replicates, blanks, reference controls, and an intentional outlier.

### Step 3: Inspect Candidates & Descriptors
1. Switch to **Page 2 (Candidate Registry)**.
2. Select `CAN-CALB-WT` to view its sequence length (317 aa), sequence checksum, and calculated theoretical descriptors (molecular weight 33,485 Da, theoretical pI 6.04).
3. View the **Engineered Variants** tab to inspect HGVS labels and design provenance.

### Step 4: Explore Assay Measurements & Outliers
1. Navigate to **Page 4 (Assay Explorer & QC)**.
2. Under **Assay Protocol**, select `p-Nitrophenyl Butyrate (p-NPB) Hydrolysis Rate`.
3. Inspect the **Replicate Distributions** dot plot. Notice how individual replicate dots are overlaid on top of the candidate box plots.
4. Switch to the **Quality Control & Outliers** tab. Observe that the batch controls passed SNR and blank signal thresholds, and observe the diagnostic outlier identified in Batch 2 for `VAR-CALB-03`.
5. Switch to **Candidate Comparison**. Compare `CAN-CALB-WT` with `VAR-CALB-01`. Review the Welch's t-test p-value and Cohen's $d$ effect size ($d > 2.0$, large effect size).

### Step 5: Execute Protein Sequence Alignment & Mutation Mapping
1. Switch to **Page 5 (Sequence Lab & Mutation)**.
2. Under **Pairwise Alignment**, select `CAN-CALB-WT` as reference and `CAN-ESTA-WT` as query. Click **Run Pairwise Alignment**.
3. View the BLOSUM62 alignment score and the three distinct percentage identity metrics (over alignment length, shorter sequence, and reference sequence).
4. Under **Mutation Mapping**, paste a reference and variant sequence with declared mutation `A3G`. Verify that EnzyScope identifies the 1-based biological coordinate and confirms label consistency.

### Step 6: Prioritize Candidates
1. Navigate to **Page 7 (Candidate Prioritization)**.
2. Select both the Esterase Activity assay and the Thermal stability assay.
3. Observe the **Feature Contribution Breakdown** chart:
   - `VAR-CALB-02` scores high on thermal stability.
   - `VAR-CALB-01` scores highest on catalytic rate.
   - `CAN-PFL-WT` receives **Insufficient Evidence** because its thermal assay has not yet been measured (it is **not** penalized with zero!).
4. Review the **Sensitivity Analysis** panel at the bottom to verify whether the ranking is robust to $\pm 20\%$ weight changes.

### Step 7: Export Reproducible Audit Report
1. Switch to **Page 8 (Reports & Audit Log)**.
2. Click **Download Audit Report (Markdown .md)** to save the full 16-section reproducible report with dataset SHA-256 hash.
3. Download the CSV exports for candidates, replicate summaries, and prioritization scores.

---

## 2. Importing Your Own Experimental Data
1. Navigate to **Page 3 (Data Import & Validation)**.
2. Upload your CSV screening file (you can test with `data/examples/screening_data_example.csv`).
3. EnzyScope previews the first rows and auto-infers column mappings.
4. Set any missing defaults (such as default assay protocol or batch ID).
5. Click to run the validation engine. Inspect any rejected rows or warnings.
6. Click **Confirm and Commit Observations to Database** to persist your data.

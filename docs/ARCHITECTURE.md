# EnzyScope — System Architecture

## 1. Overview & Architectural Philosophy
EnzyScope is engineered as a modular, research-grade scientific monolith designed for enzyme screening data management, variant comparison, sequence analysis, and evidence-based candidate prioritization.

The architecture strictly decouples:
1. **Mathematical & Statistical Computation:** Standalone, deterministic, unit-tested functions independent of UI rendering.
2. **Domain Entities & Validation:** Pydantic v2 domain models ensuring immutability, type safety, and SHA-256 cryptographic provenance.
3. **Persistence Layer:** SQLAlchemy ORM with SQLite WAL (Write-Ahead Logging) journal mode, foreign key enforcement, and explicit transaction boundaries.
4. **Research Interface:** Multi-page Streamlit dashboard providing interactive scientific visualization via Plotly.

---

## 2. Directory & Module Boundaries

```
enzyscope/
├── app.py                      # Main Streamlit application and page router
├── config.py                   # Central settings, paths, thresholds
│
├── domain/                     # Core scientific entities & controlled vocabularies
│   ├── entities.py             # Pydantic v2 entities (EnzymeCandidate, Variant, Observation, etc.)
│   ├── enums.py                # Enums (MeasurementType, NormalizationMethod, ControlRole, etc.)
│   ├── exceptions.py           # Domain exceptions (IncomparableAssaysError, etc.)
│   └── demo_data.py            # Synthetic lipase/esterase screening demonstration data
│
├── ingestion/                  # Tabular data ingestion and schema harmonization
│   ├── readers.py              # Safe CSV/TSV preview and full table parser
│   ├── column_mapping.py       # Canonical column mapping and heuristic inference
│   ├── validation.py           # Multi-tier row triage (Accepted, Flagged, Rejected)
│   └── provenance.py           # File checksum and ingestion audit records
│
├── assays/                     # Biochemical assay analytics & quality control
│   ├── definitions.py          # Pre-calibrated standard assay catalog
│   ├── replicate_analysis.py   # Replicate statistics (mean, SD, SEM, 95% CI, CV with zero guard)
│   ├── normalization.py        # Traceable normalizations (raw, blank-subtracted, fold-change, z-score)
│   ├── quality_control.py      # Non-destructive Tukey IQR (1.5x) and Modified Z-score (MAD 3.5)
│   └── batch_analysis.py       # Inter-batch control stability, ANOVA & Kruskal-Wallis
│
├── statistics/                 # Inferential statistics & hypothesis testing
│   ├── descriptive.py          # Distribution metrics, skewness, kurtosis
│   ├── uncertainty.py          # Nonparametric bootstrap percentile confidence intervals
│   ├── comparisons.py          # Pre-comparison checks, Welch's t-test, Mann-Whitney U, Cohen's d, Cliff's delta
│   └── multiple_testing.py     # Benjamini-Hochberg FDR and Bonferroni corrections
│
├── sequences/                  # Protein sequence analysis using Biopython
│   ├── parsing.py              # FASTA parsing
│   ├── validation.py           # IUPAC residue validation and checksum calculation
│   ├── descriptors.py          # MW, pI, net charge (pH 7.4), Kyte-Doolittle GRAVY, composition
│   ├── alignment.py            # Needleman-Wunsch & Smith-Waterman pairwise alignments
│   └── mutation_analysis.py    # 1-based biological coordinates, indels vs substitutions, label verification
│
├── structures/                 # Structural analysis module
│   └── parsers.py              # Local PDB parsing, C-alpha geometry, Rg, center of mass, missing intervals
│
├── prioritization/             # Explainable multi-criteria decision engine
│   ├── evidence.py             # Evidence profiling across experimental, sequence, and missing types
│   ├── scoring.py              # Weighted Min-Max multi-criteria scoring without zero imputation
│   ├── uncertainty.py          # Weight sensitivity analysis (±20% perturbation Spearman rho)
│   └── explanations.py         # Natural language score attribution generator
│
├── modeling/                   # Optional ML baselines & leakage prevention
│   ├── datasets.py             # Sequence-activity dataset preparation and group extraction
│   └── baselines.py            # Ridge regression vs Dummy baseline with fold-isolated scaling
│
├── persistence/                # Persistence & database abstraction
│   ├── database.py             # Engine creation, WAL mode pragma, session context managers
│   ├── models.py               # SQLAlchemy ORM models
│   └── repositories.py         # Data access repositories
│
├── reporting/                  # Reproducible scientific reporting & data export
│   ├── summaries.py            # 16-section reproducible scientific audit report generator
│   └── exports.py              # CSV/JSON exports with formula injection defense
│
├── security/                   # Security controls
│   ├── file_safety.py          # Upload size limits, path sanitization, CSV formula injection defense
│   └── logging.py              # Redacting log formatter for credentials
│
└── ui/                         # Streamlit presentation layer
    ├── charts/                 # Plotly visualization components
    └── pages/                  # 8 dedicated application pages
```

---

## 3. Data Flow

```mermaid
flowchart TD
    A["Raw Experimental CSV / FASTA"] --> B["Security & File Size Validation"]
    B --> C["Ingestion & Multi-Tier Validation Engine"]
    C -->|Accepted & Flagged| D[("SQLite Database (WAL Mode)")]
    C -->|Rejected| E["Validation Report (Downloadable CSV)"]
    D --> F["Assay Quality Control & Replicate Summaries"]
    D --> G["Sequence Descriptors & Biopython Alignment"]
    F --> H["Defensible Statistical Comparisons (Welch, MWU, Effect Sizes)"]
    F & G --> I["Evidence Aggregation Engine"]
    I --> J["Multi-Criteria Prioritization (MCDA)"]
    J --> K["Sensitivity Analysis (±20% Perturbations)"]
    K --> L["Reproducible Scientific Audit Report (Markdown & CSV)"]
```

---

## 4. Key Design Decisions
- **Separation of Raw vs Normalized:** Raw experimental readings are never overwritten. Normalized values are stored with explicit formula descriptions, reference values, and original units.
- **Strict Missing Data Invariant:** If a candidate is missing an assay measurement, EnzyScope **never** assigns 0.0 or average. It returns an explicit `INSUFFICIENT_EVIDENCE` status.
- **Coordinate System Clarity:** Sequences and mutations always report 1-based biological numbering alongside 0-based software indexing to eliminate ambiguity.

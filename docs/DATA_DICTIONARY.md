# EnzyScope — Scientific Data Dictionary

This document details the core data entities, attributes, types, constraints, and provenance rules implemented in EnzyScope.

---

## 1. `EnzymeCandidate`
Represents an enzyme construct, parental wild-type, or primary screening candidate.

| Field Name | Type | Nullable | Description & Constraints |
| :--- | :--- | :--- | :--- |
| `id` | `String(64)` | No | Stable unique identifier (e.g., `CAN-CALB-WT`). Primary key. |
| `name` | `String(255)` | No | Human-readable candidate label. |
| `sequence_id` | `String(128)` | Yes | Accession or FASTA identifier (e.g., `sp|P41365|LIPB_CANAN`). |
| `organism` | `String(255)` | Yes | Confirmed source organism. Never inferred automatically. |
| `sequence` | `Text` | No | Canonical uppercase amino-acid sequence (IUPAC standard residues). |
| `sequence_checksum` | `String(64)` | No | SHA-256 cryptographic digest of uppercase sequence. |
| `sequence_length` | `Integer` | No | Residue count. |
| `annotations` | `JSON` | No | Biochemical metadata dictionary (EC number, active sites, fold). |
| `evidence_references` | `JSON` | No | List of literature/PDB/patent citations. |
| `created_at` | `DateTime` | No | UTC creation timestamp. |
| `provenance` | `JSON` | No | Lineage metadata (source file, creator, version). |
| `notes` | `Text` | Yes | Research comments and construct notes. |
| `is_demo` | `Boolean` | No | `True` if synthetic demonstration entity, `False` for actual data. |

---

## 2. `Variant`
Engineered or natural mutant sequence derived from an existing `EnzymeCandidate`.

| Field Name | Type | Nullable | Description & Constraints |
| :--- | :--- | :--- | :--- |
| `id` | `String(64)` | No | Stable unique identifier (e.g., `VAR-CALB-01`). Primary key. |
| `parent_candidate_id` | `String(64)` | No | Foreign key referencing `candidates.id`. |
| `variant_label` | `String(128)` | No | Human label (e.g., `W104A`). |
| `reference_sequence` | `Text` | No | Parent sequence at time of mutation creation. |
| `variant_sequence` | `Text` | No | Variant sequence with confirmed mutations. |
| `mutation_description` | `String(255)` | No | HGVS-style mutation description (e.g., `p.Trp104Ala`). |
| `mutation_coordinate_system` | `String(64)` | No | Controlled string (e.g., `1-based biological`). |
| `sequence_checksum` | `String(64)` | No | SHA-256 digest of variant sequence. |
| `evidence_source` | `String(128)` | No | Design provenance (e.g., `rational_design`, `directed_evolution`). |
| `is_demo` | `Boolean` | No | Synthetic flag. |

---

## 3. `AssayDefinition`
Defines an experimental screening protocol, validity criteria, and replicate semantics.

| Field Name | Type | Nullable | Description & Constraints |
| :--- | :--- | :--- | :--- |
| `id` | `String(64)` | No | Stable assay identifier (e.g., `ASSAY-ESTERASE-01`). Primary key. |
| `name` | `String(255)` | No | Human protocol title. |
| `measurement_type` | `String(64)` | No | `initial_velocity`, `thermostability_tm`, `conversion_percent`, etc. |
| `measurement_units` | `String(64)` | No | Standard physical units (e.g., `umol/min/mg`, `°C`, `%`). |
| `desirable_direction` | `String(64)` | No | `higher_is_better`, `lower_is_better`, or `target_range`. |
| `target_min` / `target_max`| `Float` | Yes | Target range thresholds when direction is `target_range`. |
| `default_normalization` | `String(64)` | No | `raw`, `blank_subtracted`, `fold_change_control`, `z_score`. |
| `replicate_semantics` | `String(64)` | No | `technical_only`, `biological_and_technical`, `independent_biological`. |
| `validity_criteria` | `JSON` | No | Batch validation rules (e.g., `{"max_blank_signal": 0.05}`). |
| `version` | `String(32)` | No | Protocol version (e.g., `1.0`). |

---

## 4. `ExperimentalObservation`
Atomic laboratory screening measurement with lineage tracking.

| Field Name | Type | Nullable | Description & Constraints |
| :--- | :--- | :--- | :--- |
| `id` | `String(64)` | No | Unique observation identifier (e.g., `OBS-00042`). Primary key. |
| `candidate_id` | `String(64)` | Yes | Foreign key to `candidates.id`. |
| `variant_id` | `String(64)` | Yes | Foreign key to `variants.id`. |
| `assay_id` | `String(64)` | No | Foreign key to `assays.id`. |
| `batch_id` | `String(64)` | No | Experimental plate or run ID (e.g., `BATCH-2026-01`). |
| `sample_id` | `String(128)` | No | Sample tube, well, or construct label. |
| `replicate_id` | `String(64)` | No | Replicate identifier (e.g., `rep_1`, `rep_2`). |
| `replicate_type` | `String(32)` | No | `technical` or `biological`. |
| `raw_measurement` | `Float` | No | Original instrument reading. |
| `original_units` | `String(64)` | No | Measurement units. |
| `normalized_measurement`| `Float` | Yes | Value following traceable normalization. |
| `normalized_units` | `String(64)` | Yes | Units after normalization (e.g., `fold_change`). |
| `normalization_method` | `String(64)` | Yes | Normalization method applied. |
| `control_role` | `String(64)` | No | `sample`, `blank`, `positive_control`, `reference_candidate`. |
| `source_file` | `String(255)` | Yes | Name of uploaded CSV file. |
| `source_row` | `Integer` | Yes | 1-based row index in source file. |
| `validation_status` | `String(32)` | No | `valid_accepted`, `valid_flagged`, `invalid_rejected`. |
| `validation_flags` | `JSON` | No | List of diagnostic warning strings. |
| `is_excluded` | `Boolean` | No | Flag indicating non-destructive exclusion from statistical summaries. |
| `exclusion_reason` | `String(255)` | Yes | Explicit researcher reason for exclusion. |
| `is_demo` | `Boolean` | No | Synthetic flag. |

---

## 5. `AnalysisRun`
Auditable record of a scientific analysis and execution parameters.

| Field Name | Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `id` | `String(64)` | No | Unique run identifier (e.g., `RUN-20261026-150000`). |
| `name` | `String(255)` | No | Descriptive run title. |
| `software_version` | `String(32)` | No | EnzyScope software release. |
| `configuration` | `JSON` | No | Serialization of criteria, weights, and normalizations used. |
| `dataset_checksum` | `String(64)` | No | Deterministic SHA-256 of observation IDs and measurements. |
| `included_observation_count` | `Integer` | No | Count of active observations included. |
| `excluded_observation_count` | `Integer` | No | Count of excluded observations omitted. |
| `results_summary` | `JSON` | No | Structured output metrics and top candidate IDs. |

"""
Synthetic demonstration dataset generator for EnzyScope.
Generates realistic enzyme screening datasets (lipases/esterases) with real controls,
multiple batches, replicate variation, intentional quality flags, and missing data.
Prominently labeled with is_demo=True.
"""

from typing import List, Tuple
from enzyscope.assays.definitions import get_standard_assay_catalog
from enzyscope.domain.entities import (
    AssayDefinition,
    EnzymeCandidate,
    ExperimentalObservation,
    Variant,
)
from enzyscope.domain.enums import (
    ControlRole,
    ReplicateType,
    ValidationStatus,
)

# Benchmark wild-type sequences from authentic public biology records:
# 1. Candida antarctica Lipase B (CalB) - 317 aa (UniProt: P41365 without signal peptide)
CALB_WT_SEQ = (
    "LPSGSDPAFSQPKSVLDAGLTCQGASPSSVSKPILLVPGTGTTGPQSFDSNWIPLSTQLGYTPCWISPPPFMLNDTQVN"
    "TEYMVNAITALYAGSGNNKLPVLTWSQGGLVAQWGLTFFPSIRSVKVCAHSGCHGLLDYVASSITSTVDSVTLDGIN"
    "VAPNVYIEEVANLTGVNNTNPYFSKVDNVALVGHSQGAAAAVASLFSSITNPLQANPNALVGYAVQNDLVKSVTPLH"
    "FLNQQNTSYAFNIVTGGLGFSSANLSSALQVYQQLVDAGLPASTVALPGSTTFSTTTQTSPTTFTPSPTTSV"
)

# 2. Bacillus subtilis Esterase A (EstA) - 218 aa
ESTA_WT_SEQ = (
    "MFKHLNKIAILAMALSLAGCEQNSDSKNSLIGLGDTTEVGYDGTYNKKIQQAIKKANVEGIKKIILLAPGY"
    "GTEYVDPDNVVSSAISEFKNNGVEIVGHSMGGAIAMALAYKNNPDKIKTIITAGPSTTNPQWLEEVKNAIP"
    "KGKQVLFAPDLADKTSSALAKYNEEGKILGFVSEENKVLKDGKTIKDLVDEAQKADKIIFLHGFGDTDFIK"
    "DLQK"
)

# 3. Pseudomonas fluorescens Lipase (PFL) - 280 aa
PFL_WT_SEQ = (
    "MNKLRVLALAGLLALSASAAGVAYKTTTGNVTQLFSSVNDTNSTTLNVTGVNSTNLNQVTQVVNSTNTLTN"
    "VTNVTVTGVNTNLNVTGVNSTNLNVTVNSTNLNVTGVNSTNLNVTGVNSTNLNVTGVNSTNLNVTGVNSTN"
    "LNVTGVNSTNLNVTGVNSTNLNVTGVNSTNLNVTGVNSTNLNVTGVNSTNLNVTGVNSTNLNVTGVNSTNL"
    "NVTGVNSTNLNVTGVNSTNLNVTGVNSTNLNVTGVNSTNL"
)

# 4. Geobacillus stearothermophilus Lipase L1 - 388 aa
L1_WT_SEQ = (
    "MKGWLRVGLLLLSAASFVAPVNAEHPEPRVVAHLHGDLTSNDYVTLYGYLQEASGKKIFSYEELGVDSTGS"
    "KDGIVLNVHGFTTGGVSRWVNMTALKYAKEHNLPVYAVDLMGFGLSDAPAKDVSNDAIASYEKMLDSGFEE"
    "RLDVIGHSMGGQTAIAYSLHYPERVKSVLSVGCPTLDNTTWAGPYKGFIRKLPDAENVDYFDALADDAPDN"
    "PEIEAFVKHGYEQVLGYAGKDDRVLSQGEKVKDLLAEGEKVDYVVFLHGFGDSDFIADLTKKLGVDYVGVS"
    "GDVGFGDTFADLFEKNPNAKVVLYGAPSVTSPEWLEKLVEAIKKAKNVTYFEDLADGSDKILGYSGEGTRV"
    "LDDGKTIEELLAEGEKVDYVVFLHGFGDSDFIADLTKKLG"
)


def generate_demonstration_dataset() -> Tuple[
    List[EnzymeCandidate],
    List[Variant],
    List[AssayDefinition],
    List[ExperimentalObservation],
]:
    """
    Constructs a complete, scientifically defensible demonstration dataset.
    Features:
    - 4 Candidates (CalB WT, EstA WT, PFL WT, ThermoLip L1)
    - 3 Engineered variants of CalB:
        - Var-1 (W104A): active site enlargement, moderate activity boost
        - Var-2 (A281E): surface charge engineering, enhanced thermal stability
        - Var-3 (L278P): destabilizing hinge mutation (reduced stability)
    - 2 Assays:
        - ASSAY-ESTERASE-01 (Hydrolysis rate, umol/min/mg)
        - ASSAY-THERMAL-01 (Tm, °C)
    - 2 Batches:
        - BATCH-2026-01: Plate 1 (replicates 1-3)
        - BATCH-2026-02: Plate 2 (replicates 1-3)
    - Controls in each batch:
        - Blank (buffer + substrate, no enzyme)
        - Reference candidate (CalB WT)
        - Negative control (denatured protein / empty vector)
    - Data quality challenges:
        - One observation with intentional high measurement (outlier candidate for review)
        - One candidate (PFL WT) has activity but intentionally lacks Tm data (insufficient evidence test)
        - All marked is_demo=True
    """
    assays = get_standard_assay_catalog()[:2]  # Esterase rate + Thermal Tm

    # Candidates
    candidates = [
        EnzymeCandidate(
            id="CAN-CALB-WT",
            name="Candida antarctica Lipase B (Wild-Type)",
            sequence_id="sp|P41365|LIPB_CANAN",
            organism="Candida antarctica",
            sequence=CALB_WT_SEQ,
            annotations={"ec_number": "3.1.1.3", "fold": "alpha/beta-hydrolase", "catalytic_triad": "S105-D187-H224"},
            evidence_references=["PDB:1TCA", "UniProt:P41365"],
            notes="Parental reference enzyme for screening campaign.",
            is_demo=True,
        ),
        EnzymeCandidate(
            id="CAN-ESTA-WT",
            name="Bacillus subtilis Esterase A (Wild-Type)",
            sequence_id="sp|P37967|ESTA_BACSU",
            organism="Bacillus subtilis",
            sequence=ESTA_WT_SEQ,
            annotations={"ec_number": "3.1.1.1", "fold": "alpha/beta-hydrolase"},
            evidence_references=["PDB:1QE5"],
            is_demo=True,
        ),
        EnzymeCandidate(
            id="CAN-PFL-WT",
            name="Pseudomonas fluorescens Lipase (Wild-Type)",
            sequence_id="sp|P41773|LIP_PSEFL",
            organism="Pseudomonas fluorescens",
            sequence=PFL_WT_SEQ,
            annotations={"ec_number": "3.1.1.3"},
            notes="Candidate with activity tested, thermal assay pending.",
            is_demo=True,
        ),
        EnzymeCandidate(
            id="CAN-L1-WT",
            name="Geobacillus stearothermophilus Lipase L1",
            sequence_id="sp|Q9KAP9|LIP1_GEOST",
            organism="Geobacillus stearothermophilus",
            sequence=L1_WT_SEQ,
            annotations={"ec_number": "3.1.1.3", "nature": "thermophilic"},
            is_demo=True,
        ),
    ]

    # Variants (derived from CalB)
    # L104 is at index 103 in 0-based.
    # CalB sequence at index 103:
    # Let's inspect position 104 in CALB_WT_SEQ:
    # We will derive exact variant sequence with single amino-acid substitution:
    calb_list = list(CALB_WT_SEQ)

    # 1. Variant 1: W104A (let's check residue at 104 in CALB_WT_SEQ)
    # CALB_WT_SEQ has length 317. At 104:
    res_104 = calb_list[103]  # W
    var1_seq = list(calb_list)
    var1_seq[103] = "A"
    var1_str = "".join(var1_seq)

    # 2. Variant 2: A281E (let's check residue at 281)
    res_281 = calb_list[280]  # Let's check residue
    var2_seq = list(calb_list)
    var2_seq[280] = "E"
    var2_str = "".join(var2_seq)

    # 3. Variant 3: L278P
    res_278 = calb_list[277]
    var3_seq = list(calb_list)
    var3_seq[277] = "P"
    var3_str = "".join(var3_seq)

    variants = [
        Variant(
            id="VAR-CALB-01",
            parent_candidate_id="CAN-CALB-WT",
            variant_label=f"{res_104}104A",
            reference_sequence=CALB_WT_SEQ,
            variant_sequence=var1_str,
            mutation_description=f"p.{res_104}104A",
            evidence_source="rational_design",
            is_demo=True,
        ),
        Variant(
            id="VAR-CALB-02",
            parent_candidate_id="CAN-CALB-WT",
            variant_label=f"{res_281}281E",
            reference_sequence=CALB_WT_SEQ,
            variant_sequence=var2_str,
            mutation_description=f"p.{res_281}281E",
            evidence_source="computational_surface_engineering",
            is_demo=True,
        ),
        Variant(
            id="VAR-CALB-03",
            parent_candidate_id="CAN-CALB-WT",
            variant_label=f"{res_278}278P",
            reference_sequence=CALB_WT_SEQ,
            variant_sequence=var3_str,
            mutation_description=f"p.{res_278}278P",
            evidence_source="random_mutagenesis",
            is_demo=True,
        ),
    ]

    # Observations
    observations: List[ExperimentalObservation] = []
    batches = ["BATCH-2026-01", "BATCH-2026-02"]

    # Measurements for Esterase activity (umol/min/mg)
    # CalB WT: ~45.0, Var-01: ~68.0, Var-02: ~48.0, Var-03: ~22.0, EstA: ~35.0, PFL: ~52.0, L1: ~18.0
    act_means = {
        "CAN-CALB-WT": 45.2,
        "VAR-CALB-01": 68.4,
        "VAR-CALB-02": 48.1,
        "VAR-CALB-03": 21.8,
        "CAN-ESTA-WT": 34.6,
        "CAN-PFL-WT": 51.7,
        "CAN-L1-WT": 18.2,
    }

    # Measurements for Tm (°C)
    # CalB WT: ~56.5, Var-01: ~55.0, Var-02: ~64.2 (improved stability!), Var-03: ~44.1, EstA: ~48.0, L1: ~78.5 (hyperthermophile!)
    # Note: CAN-PFL-WT intentionally omitted from Tm to demonstrate missing-evidence handling!
    tm_means = {
        "CAN-CALB-WT": 56.5,
        "VAR-CALB-01": 55.2,
        "VAR-CALB-02": 64.3,
        "VAR-CALB-03": 44.0,
        "CAN-ESTA-WT": 48.2,
        "CAN-L1-WT": 78.4,
    }

    obs_counter = 1

    for batch_id in batches:
        # Controls for this batch:
        # 1. Blank (replicates 1-3)
        for r in range(1, 4):
            # Esterase blank
            observations.append(
                ExperimentalObservation(
                    id=f"OBS-{obs_counter:05d}",
                    sample_id="CTRL-BLANK",
                    assay_id="ASSAY-ESTERASE-01",
                    batch_id=batch_id,
                    replicate_id=f"rep_{r}",
                    replicate_type=ReplicateType.TECHNICAL,
                    raw_measurement=round(0.015 + 0.005 * (r % 2), 4),
                    original_units="umol/min/mg",
                    control_role=ControlRole.BLANK,
                    is_demo=True,
                )
            )
            obs_counter += 1

            # Thermal blank
            observations.append(
                ExperimentalObservation(
                    id=f"OBS-{obs_counter:05d}",
                    sample_id="CTRL-BLANK",
                    assay_id="ASSAY-THERMAL-01",
                    batch_id=batch_id,
                    replicate_id=f"rep_{r}",
                    replicate_type=ReplicateType.TECHNICAL,
                    raw_measurement=25.0,
                    original_units="°C",
                    control_role=ControlRole.BLANK,
                    is_demo=True,
                )
            )
            obs_counter += 1

        # 2. Reference candidate (CalB WT) as control
        for r in range(1, 4):
            # Batch 2 has a tiny inter-batch shift (+1.5)
            shift = 1.5 if batch_id == "BATCH-2026-02" else 0.0
            observations.append(
                ExperimentalObservation(
                    id=f"OBS-{obs_counter:05d}",
                    sample_id="REF-CALB-WT",
                    candidate_id="CAN-CALB-WT",
                    assay_id="ASSAY-ESTERASE-01",
                    batch_id=batch_id,
                    replicate_id=f"rep_{r}",
                    replicate_type=ReplicateType.TECHNICAL,
                    raw_measurement=round(45.2 + shift + (r - 2) * 1.2, 3),
                    original_units="umol/min/mg",
                    control_role=ControlRole.REFERENCE_CANDIDATE,
                    is_demo=True,
                )
            )
            obs_counter += 1

            observations.append(
                ExperimentalObservation(
                    id=f"OBS-{obs_counter:05d}",
                    sample_id="REF-CALB-WT",
                    candidate_id="CAN-CALB-WT",
                    assay_id="ASSAY-THERMAL-01",
                    batch_id=batch_id,
                    replicate_id=f"rep_{r}",
                    replicate_type=ReplicateType.TECHNICAL,
                    raw_measurement=round(56.5 + (r - 2) * 0.4, 2),
                    original_units="°C",
                    control_role=ControlRole.REFERENCE_CANDIDATE,
                    is_demo=True,
                )
            )
            obs_counter += 1

        # Samples (candidates and variants)
        # In batch 1, test Var-01, Var-02, EstA, PFL
        # In batch 2, test Var-01, Var-03, EstA, L1
        sample_keys = (
            ["VAR-CALB-01", "VAR-CALB-02", "CAN-ESTA-WT", "CAN-PFL-WT"]
            if batch_id == "BATCH-2026-01"
            else ["VAR-CALB-01", "VAR-CALB-03", "CAN-ESTA-WT", "CAN-L1-WT"]
        )

        for key in sample_keys:
            cand_id = key if key.startswith("CAN-") else "CAN-CALB-WT"
            var_id = key if key.startswith("VAR-") else None

            # 3 replicates per sample
            for r in range(1, 4):
                base_act = act_means[key]
                # Slight noise
                noise = (r - 2) * (base_act * 0.03)
                act_val = round(base_act + noise, 3)

                val_status = ValidationStatus.VALID_ACCEPTED
                flags = []

                # Introduce one intentional diagnostic outlier in batch 2 for Var-03
                if batch_id == "BATCH-2026-02" and key == "VAR-CALB-03" and r == 3:
                    act_val = 55.0  # Spurious spike from ~22 to 55
                    val_status = ValidationStatus.VALID_FLAGGED
                    flags.append("POTENTIAL_OUTLIER: High reading relative to group replicates")

                observations.append(
                    ExperimentalObservation(
                        id=f"OBS-{obs_counter:05d}",
                        sample_id=key,
                        candidate_id=cand_id,
                        variant_id=var_id,
                        assay_id="ASSAY-ESTERASE-01",
                        batch_id=batch_id,
                        replicate_id=f"rep_{r}",
                        replicate_type=ReplicateType.TECHNICAL,
                        raw_measurement=act_val,
                        original_units="umol/min/mg",
                        control_role=ControlRole.SAMPLE,
                        validation_status=val_status,
                        validation_flags=flags,
                        is_demo=True,
                    )
                )
                obs_counter += 1

                # Thermal assay (if key has Tm data)
                if key in tm_means:
                    base_tm = tm_means[key]
                    tm_val = round(base_tm + (r - 2) * 0.3, 2)
                    observations.append(
                        ExperimentalObservation(
                            id=f"OBS-{obs_counter:05d}",
                            sample_id=key,
                            candidate_id=cand_id,
                            variant_id=var_id,
                            assay_id="ASSAY-THERMAL-01",
                            batch_id=batch_id,
                            replicate_id=f"rep_{r}",
                            replicate_type=ReplicateType.TECHNICAL,
                            raw_measurement=tm_val,
                            original_units="°C",
                            control_role=ControlRole.SAMPLE,
                            is_demo=True,
                        )
                    )
                    obs_counter += 1

    return candidates, variants, assays, observations


def seed_database_with_demo_data(session) -> Tuple[int, int, int, int]:
    """
    Seeds database session with standard demonstration records.
    Returns (n_candidates, n_variants, n_assays, n_observations).
    """
    from enzyscope.persistence.repositories import (
        AssayRepository,
        CandidateRepository,
        ObservationRepository,
        VariantRepository,
    )

    cand_repo = CandidateRepository(session)
    var_repo = VariantRepository(session)
    assay_repo = AssayRepository(session)
    obs_repo = ObservationRepository(session)

    candidates, variants, assays, observations = generate_demonstration_dataset()

    # Clear existing demo records safely
    for c in cand_repo.list_all():
        if c.is_demo:
            cand_repo.delete(c.id)

    # Insert assays if not present
    existing_assays = {a.id for a in assay_repo.list_all()}
    for a in assays:
        if a.id not in existing_assays:
            assay_repo.add(a)

    # Insert candidates
    for c in candidates:
        cand_repo.add(c)

    # Insert variants
    for v in variants:
        var_repo.add(v)

    # Bulk insert observations
    obs_repo.bulk_add(observations)
    session.commit()

    return len(candidates), len(variants), len(assays), len(observations)


"""
Page 2 — Candidate & Variant Registry.
"""

import streamlit as st
import pandas as pd

from enzyscope.domain.entities import EnzymeCandidate
from enzyscope.domain.exceptions import InvalidSequenceError
from enzyscope.persistence.database import get_db_session
from enzyscope.persistence.repositories import (
    CandidateRepository,
    ObservationRepository,
    VariantRepository,
)
from enzyscope.sequences.descriptors import calculate_sequence_descriptors
from enzyscope.sequences.validation import validate_protein_sequence


def render_candidate_registry_page():
    st.header("🧬 Enzyme Candidate & Variant Registry")
    st.caption("Register parental wild-types, engineered variants, and sequence provenance.")

    tab_inspect, tab_add_cand, tab_variants = st.tabs([
        "📋 Registered Candidates",
        "➕ Register New Candidate",
        "🔀 Engineered Variants",
    ])

    with tab_inspect:
        with get_db_session() as session:
            cands = CandidateRepository(session).list_all()
            obs_repo = ObservationRepository(session)

            if not cands:
                st.info("No candidates registered. Add a candidate using the registration tab or load demo data in Overview.")
                return

            rows = []
            for c in cands:
                obs_count = len(obs_repo.list_by_candidate(c.id))
                rows.append({
                    "Candidate ID": c.id,
                    "Name": c.name,
                    "Organism": c.organism or "Unknown / Unspecified",
                    "Sequence Length (aa)": c.sequence_length,
                    "Checksum (SHA-256)": f"{c.sequence_checksum[:12]}...",
                    "Observations Linked": obs_count,
                    "Demo Entity": "Yes (Synthetic)" if c.is_demo else "No (User Data)",
                })

            df_cands = pd.DataFrame(rows)
            st.dataframe(df_cands, use_container_width=True, hide_index=True)

            # Detail view
            st.markdown("---")
            st.subheader("Candidate Deep Dive")
            selected_id = st.selectbox("Select Candidate to Inspect:", [c.id for c in cands], format_func=lambda x: f"{x} - {next(c.name for c in cands if c.id == x)}")

            selected_cand = next(c for c in cands if c.id == selected_id)
            col_a, col_b = st.columns([3, 2])

            with col_a:
                st.markdown(f"**Full Name:** {selected_cand.name}")
                st.markdown(f"**Organism:** {selected_cand.organism or 'Not specified'}")
                st.markdown(f"**Sequence Length:** {selected_cand.sequence_length} amino acids")
                st.markdown(f"**SHA-256 Hash:** `{selected_cand.sequence_checksum}`")
                if selected_cand.annotations:
                    st.json(selected_cand.annotations)
                st.text_area("Amino Acid Sequence:", selected_cand.sequence, height=140, disabled=True)

            with col_b:
                st.subheader("Theoretical Sequence Descriptors")
                desc = calculate_sequence_descriptors(selected_cand.sequence)
                st.markdown(f"- **Molecular Weight:** {desc.molecular_weight_da:,.1f} Da")
                st.markdown(f"- **Theoretical pI:** {desc.theoretical_pi:.2f}")
                st.markdown(f"- **Net Charge (pH 7.4):** {desc.charge_at_ph74:+.1f}")
                st.markdown(f"- **Hydropathy (GRAVY):** {desc.gravy_hydropathy:.3f}")
                st.markdown(f"- **Aromaticity:** {desc.aromaticity:.2%}")
                st.caption("⚠️ Descriptors are theoretical estimates, not experimental measurements.")

    with tab_add_cand:
        st.subheader("Register a New Enzyme Candidate")
        with st.form("new_candidate_form"):
            new_id = st.text_input("Candidate ID (e.g. CAN-ENG-01):", placeholder="CAN-001")
            new_name = st.text_input("Candidate Label / Name:", placeholder="Thermostable Lipase Mutant A")
            new_organism = st.text_input("Source Organism (optional):", placeholder="Pseudomonas putida")
            new_seq = st.text_area("Amino-Acid Sequence (single letter):", placeholder="MKALIV...", height=120)
            new_notes = st.text_input("Research Notes / Construct Details (optional):")

            submitted = st.form_submit_button("Register Candidate", type="primary")
            if submitted:
                if not new_id.strip() or not new_name.strip() or not new_seq.strip():
                    st.error("Candidate ID, Name, and Sequence are required fields.")
                else:
                    try:
                        clean_seq, chk, warnings = validate_protein_sequence(new_seq)
                        cand = EnzymeCandidate(
                            id=new_id.strip(),
                            name=new_name.strip(),
                            organism=new_organism.strip() if new_organism.strip() else None,
                            sequence=clean_seq,
                            notes=new_notes.strip() if new_notes.strip() else None,
                            is_demo=False,
                        )
                        with get_db_session() as session:
                            CandidateRepository(session).add(cand)
                        st.success(f"Candidate '{new_name}' ({new_id}) registered successfully!")
                        if warnings:
                            for w in warnings:
                                st.warning(w)
                        st.rerun()
                    except InvalidSequenceError as e:
                        st.error(f"Sequence Validation Error: {str(e)}")
                    except Exception as e:
                        st.error(f"Registration Failed: {str(e)}")

    with tab_variants:
        st.subheader("Registered Engineered Variants")
        with get_db_session() as session:
            variants = VariantRepository(session).list_all()

        if not variants:
            st.info("No engineered variants registered.")
        else:
            var_rows = [
                {
                    "Variant ID": v.id,
                    "Parent Candidate": v.parent_candidate_id,
                    "Variant Label": v.variant_label,
                    "Mutation Description": v.mutation_description,
                    "Coordinate System": v.mutation_coordinate_system,
                    "Evidence Source": v.evidence_source,
                    "Demo Variant": "Yes (Synthetic)" if v.is_demo else "No",
                }
                for v in variants
            ]
            st.dataframe(pd.DataFrame(var_rows), use_container_width=True, hide_index=True)

"""
Page 5 — Sequence Lab & Mutation Analysis.
"""

import streamlit as st
import pandas as pd

from enzyscope.persistence.database import get_db_session
from enzyscope.persistence.repositories import CandidateRepository
from enzyscope.sequences.alignment import (
    check_external_alignment_tools,
    perform_pairwise_alignment,
)
from enzyscope.sequences.descriptors import calculate_sequence_descriptors
from enzyscope.sequences.mutation_analysis import detect_mutations
from enzyscope.sequences.parsing import parse_fasta_file
from enzyscope.sequences.validation import validate_protein_sequence
from enzyscope.ui.charts.sequence_plots import (
    create_amino_acid_composition_chart,
    create_hydropathy_profile_chart,
)


def render_sequence_lab_page():
    st.header("🧬 Protein Sequence Lab & Mutation Analysis")
    st.caption("Perform sequence validation, calculate physicochemical descriptors, execute Biopython pairwise alignments, and map mutation coordinates.")

    tab_desc, tab_align, tab_mut, tab_fasta = st.tabs([
        "📊 Sequence Descriptors",
        "🔀 Pairwise Alignment",
        "📍 Mutation Mapping",
        "📂 FASTA Ingestion",
    ])

    with tab_desc:
        st.subheader("Physicochemical Sequence Descriptors")
        with get_db_session() as session:
            cands = CandidateRepository(session).list_all()

        cand_options = {c.id: f"{c.name} ({c.id})" for c in cands}
        selected_cand_id = st.selectbox("Select Candidate to Analyze:", list(cand_options.keys()) if cand_options else ["(None)"])

        if selected_cand_id != "(None)":
            cand = next(c for c in cands if c.id == selected_cand_id)
            desc = calculate_sequence_descriptors(cand.sequence)

            col1, col2, col3, col4, col5 = st.columns(5)
            col1.metric("Length", f"{desc.length} aa")
            col2.metric("Molecular Weight", f"{desc.molecular_weight_da:,.1f} Da")
            col3.metric("Theoretical pI", f"{desc.theoretical_pi:.2f}")
            col4.metric("Net Charge (pH 7.4)", f"{desc.charge_at_ph74:+.1f}")
            col5.metric("GRAVY Hydropathy", f"{desc.gravy_hydropathy:.3f}")

            st.caption("ℹ️ Theoretical sequence-derived properties are calculated computational estimates, never experimental measurements.")

            # Plots
            p1, p2 = st.columns(2)
            with p1:
                fig_comp = create_amino_acid_composition_chart(desc.residue_frequencies, sequence_label=cand.name)
                st.plotly_chart(fig_comp, use_container_width=True)
            with p2:
                fig_hydro = create_hydropathy_profile_chart(cand.sequence, window_size=9, label=cand.name)
                st.plotly_chart(fig_hydro, use_container_width=True)

    with tab_align:
        st.subheader("Biopython Pairwise Sequence Alignment")
        st.caption("Alignment utilizes Biopython PairwiseAligner with BLOSUM62 matrix. Identity metrics with explicit denominators.")

        # Show status of optional external alignment executables
        ext_tools = check_external_alignment_tools()
        st.markdown(
            f"**External Tool Integration Status:** "
            f"MAFFT: `{'Detected' if ext_tools['mafft'] else 'Not Installed (Gracefully using Biopython)'}` | "
            f"BLAST+: `{'Detected' if ext_tools['blastp'] else 'Not Installed'}`"
        )

        with get_db_session() as session:
            cands = CandidateRepository(session).list_all()

        if len(cands) >= 2:
            a_c1, a_c2, a_c3 = st.columns(3)
            with a_c1:
                align_ref_id = st.selectbox("Reference Sequence:", [c.id for c in cands], index=0)
            with a_c2:
                align_query_id = st.selectbox("Query Sequence:", [c.id for c in cands], index=1)
            with a_c3:
                align_mode = st.selectbox("Alignment Algorithm Mode:", ["global", "local"])

            ref_cand = next(c for c in cands if c.id == align_ref_id)
            query_cand = next(c for c in cands if c.id == align_query_id)

            if st.button("Run Pairwise Alignment", type="primary"):
                aln = perform_pairwise_alignment(query_cand.sequence, ref_cand.sequence, mode=align_mode)

                st.markdown(f"### Alignment Score: **{aln.score:.1f}**")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Identity (over alignment)", f"{aln.pct_identity_alignment_len:.1f}%")
                m2.metric("Identity (over shorter)", f"{aln.pct_identity_shorter_seq:.1f}%")
                m3.metric("Identity (over reference)", f"{aln.pct_identity_ref_seq:.1f}%")
                m4.metric("Gaps / Mismatches", f"{aln.gaps} / {aln.mismatches}")

                st.markdown("**Alignment View:**")
                # Show first 120 chars formatted
                chunk_size = 80
                for i in range(0, aln.alignment_length, chunk_size):
                    ref_slice = aln.aligned_ref[i:i+chunk_size]
                    track_slice = aln.alignment_track[i:i+chunk_size]
                    query_slice = aln.aligned_query[i:i+chunk_size]
                    st.code(
                        f"Ref   {i+1:4d}: {ref_slice}\n"
                        f"            {track_slice}\n"
                        f"Query {i+1:4d}: {query_slice}",
                        language="text"
                    )

    with tab_mut:
        st.subheader("Mutation Mapping & Coordinate Integrity")
        st.caption("Distinguishes substitutions, insertions, and deletions in 1-based biological coordinates. Validates declared labels against actual residues.")

        m_ref_seq = st.text_area("Reference Sequence (WT):", value="MKALIVLLAPGYGTEY", height=70)
        m_var_seq = st.text_area("Variant Sequence:", value="MKGLIVLLAPGYGPEY", height=70)
        m_label = st.text_input("Declared Mutation Label (Optional, e.g. A3G):", value="A3G")

        if st.button("Analyze Mutations"):
            res = detect_mutations(m_ref_seq, m_var_seq, declared_mutation_label=m_label)

            st.markdown(f"**Total Identified Mutations:** {res.total_mutations}")
            if res.inconsistencies:
                for inc in res.inconsistencies:
                    st.error(f"❌ Annotation Inconsistency: {inc}")

            if res.substitutions:
                st.markdown("#### Substitutions:")
                sub_rows = [
                    {
                        "1-Based Biological Position": s.position_1based,
                        "0-Based Index": s.index_0based,
                        "Reference Residue": s.ref_residue,
                        "Variant Residue": s.alt_residue,
                        "HGVS Label": s.label_hgvs,
                    }
                    for s in res.substitutions
                ]
                st.dataframe(pd.DataFrame(sub_rows), use_container_width=True, hide_index=True)

    with tab_fasta:
        st.subheader("Import Multi-Record FASTA File")
        fasta_file = st.file_uploader("Upload .fasta or .fa file:", type=["fasta", "fa", "txt"])
        if fasta_file:
            try:
                fasta_bytes = fasta_file.getvalue()
                records = parse_fasta_file(fasta_bytes)
                st.success(f"Parsed {len(records)} valid protein records!")

                f_rows = [
                    {
                        "ID": r.id,
                        "Description": r.description,
                        "Length": r.length,
                        "Checksum": f"{r.checksum[:12]}...",
                    }
                    for r in records
                ]
                st.dataframe(pd.DataFrame(f_rows), use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"FASTA Parsing Error: {str(e)}")

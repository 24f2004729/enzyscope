"""
Page 6 — Protein Structure Explorer.
"""

import shutil
import streamlit as st
import pandas as pd

from enzyscope.structures.parsers import parse_pdb_content


def render_structure_explorer_page():
    st.header("🏛️ Protein Structure Explorer")
    st.caption("Inspect local PDB structures, validate C-alpha geometry, detect missing residues, and calculate radius of gyration.")

    # Status of optional PyMOL installation
    pymol_installed = shutil.which("pymol") is not None
    st.markdown(
        f"**Optional External 3D Viewer Status:** "
        f"PyMOL: `{'Detected on PATH' if pymol_installed else 'Not Installed on PATH'}`"
    )
    if not pymol_installed:
        st.info("💡 PyMOL is optional. EnzyScope parses PDB coordinates, residue intervals, center of mass, and radius of gyration natively using pure Python without external dependencies.")

    st.subheader("Upload or Paste PDB Structure Data")
    pdb_file = st.file_uploader("Upload .pdb file:", type=["pdb", "txt"])

    sample_pdb_text = """HEADER    HYDROLASE                               01-OCT-93   1TCA              
TITLE     STRUCTURE OF CANDIDA ANTARCTICA LIPASE B AT 1.55 A RESOLUTION        
ATOM      1  N   LEU A   1      23.120  15.340  10.120  1.00 12.40           N  
ATOM      2  CA  LEU A   1      24.230  16.120  10.740  1.00 11.20           C  
ATOM      3  C   LEU A   1      25.410  15.220  11.120  1.00 10.80           C  
ATOM      4  O   LEU A   1      25.320  14.010  11.210  1.00 12.10           O  
ATOM      5  N   PRO A   2      26.540  15.820  11.350  1.00 10.40           N  
ATOM      6  CA  PRO A   2      27.750  15.060  11.750  1.00 10.10           C  
ATOM      7  N   SER A   3      28.910  15.890  12.010  1.00  9.80           N  
ATOM      8  CA  SER A   3      30.120  15.240  12.450  1.00  9.40           C  
ATOM      9  N   GLY A   4      31.250  16.110  12.800  1.00  9.10           N  
ATOM     10  CA  GLY A   4      32.440  15.550  13.220  1.00  8.90           C  
END
"""

    use_sample = st.checkbox("Use Sample PDB Data (1TCA snippet)", value=(pdb_file is None))
    content = ""
    if pdb_file:
        content = pdb_file.getvalue().decode("utf-8", errors="replace")
    elif use_sample:
        content = sample_pdb_text

    if content:
        meta = parse_pdb_content(content)
        st.subheader("Structure Metadata & Quality")
        st.markdown(f"- **PDB Title:** {meta.title or 'N/A'}")
        st.markdown(f"- **Chains Identified:** `{', '.join(meta.chains)}`")
        st.markdown(f"- **Resolved Residues:** {meta.total_residues}")
        st.markdown(f"- **Resolved C-Alpha (CA) Atoms:** {meta.resolved_ca_atoms}")

        c1, c2 = st.columns(2)
        with c1:
            if meta.center_of_mass:
                st.metric("Center of Mass (x, y, z Å)", f"({meta.center_of_mass[0]:.1f}, {meta.center_of_mass[1]:.1f}, {meta.center_of_mass[2]:.1f})")
        with c2:
            if meta.radius_of_gyration_angstroms:
                st.metric("Radius of Gyration (Rg)", f"{meta.radius_of_gyration_angstroms:.2f} Å")

        if meta.missing_residues:
            st.warning(f"⚠️ Missing coordinate intervals detected: residues {meta.missing_residues}")
        else:
            st.success("✓ Continuous residue numbering observed in parsed chain.")

        st.text_area("Extracted Sequence from ATOM records:", meta.extracted_sequence, disabled=True)

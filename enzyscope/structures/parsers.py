"""
Protein structure parser and geometric descriptor extractor.
Parses local PDB files, extracts chains and C-alpha coordinates,
detects missing residues, and computes radius of gyration and center of mass.
Zero fabricated docking scores or structural predictions.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import numpy as np
from pydantic import BaseModel, Field

from enzyscope.domain.exceptions import SecurityValidationError
from enzyscope.security.file_safety import validate_file_size

# Standard 3-letter to 1-letter amino acid code mapping
THREE_TO_ONE = {
    "ALA": "A", "CYS": "C", "ASP": "D", "GLU": "E", "PHE": "F",
    "GLY": "G", "HIS": "H", "ILE": "I", "LYS": "K", "LEU": "L",
    "MET": "M", "ASN": "N", "PRO": "P", "GLN": "Q", "ARG": "R",
    "SER": "S", "THR": "T", "VAL": "V", "TRP": "W", "TYR": "Y",
    "MSE": "M", "SEC": "U", "PYL": "O"
}


class StructureResidue(BaseModel):
    chain_id: str
    residue_name: str
    amino_acid_1letter: str
    residue_number: int
    ca_coord: Optional[Tuple[float, float, float]] = None


class StructureMetadata(BaseModel):
    title: Optional[str] = None
    chains: List[str]
    total_residues: int
    resolved_ca_atoms: int
    missing_residues: List[int] = Field(default_factory=list)
    center_of_mass: Optional[Tuple[float, float, float]] = None
    radius_of_gyration_angstroms: Optional[float] = None
    extracted_sequence: str
    warnings: List[str] = Field(default_factory=list)


def parse_pdb_content(content: str) -> StructureMetadata:
    """
    Parses PDB ATOM records into chain residues and geometric metrics.
    """
    lines = content.splitlines()
    title = None
    residues_by_chain: Dict[str, Dict[int, StructureResidue]] = {}
    ca_coords: List[Tuple[float, float, float]] = []
    warnings: List[str] = []

    for line in lines:
        if line.startswith("TITLE"):
            title = line[10:].strip() if not title else title + " " + line[10:].strip()
        elif line.startswith("ATOM  "):
            atom_name = line[12:16].strip()
            res_name = line[17:20].strip()
            chain_id = line[21].strip() or "A"
            try:
                res_num = int(line[22:26].strip())
                x = float(line[30:38].strip())
                y = float(line[38:46].strip())
                z = float(line[46:54].strip())
            except ValueError:
                continue

            aa_1letter = THREE_TO_ONE.get(res_name.upper(), "X")
            if chain_id not in residues_by_chain:
                residues_by_chain[chain_id] = {}

            if res_num not in residues_by_chain[chain_id]:
                residues_by_chain[chain_id][res_num] = StructureResidue(
                    chain_id=chain_id,
                    residue_name=res_name,
                    amino_acid_1letter=aa_1letter,
                    residue_number=res_num,
                )

            if atom_name == "CA":
                residues_by_chain[chain_id][res_num].ca_coord = (x, y, z)
                ca_coords.append((x, y, z))

    if not residues_by_chain:
        warnings.append("No ATOM records found in PDB content.")
        return StructureMetadata(
            title=title,
            chains=[],
            total_residues=0,
            resolved_ca_atoms=0,
            extracted_sequence="",
            warnings=warnings,
        )

    chains = sorted(residues_by_chain.keys())
    primary_chain = chains[0]
    sorted_res = sorted(residues_by_chain[primary_chain].values(), key=lambda r: r.residue_number)

    seq_1letter = "".join(r.amino_acid_1letter for r in sorted_res)
    res_numbers = [r.residue_number for r in sorted_res]

    # Detect missing residue intervals in primary chain
    missing: List[int] = []
    if res_numbers:
        min_res, max_res = min(res_numbers), max(res_numbers)
        present_set = set(res_numbers)
        for expected in range(min_res, max_res + 1):
            if expected not in present_set:
                missing.append(expected)

    # Calculate center of mass and radius of gyration
    com = None
    rg = None
    if ca_coords:
        coords_arr = np.array(ca_coords, dtype=float)
        com_arr = np.mean(coords_arr, axis=0)
        com = (float(com_arr[0]), float(com_arr[1]), float(com_arr[2]))
        # Rg = sqrt( 1/N * sum( |r_i - com|^2 ) )
        rg_val = float(np.sqrt(np.mean(np.sum((coords_arr - com_arr) ** 2, axis=1))))
        rg = round(rg_val, 2)

    return StructureMetadata(
        title=title,
        chains=chains,
        total_residues=len(sorted_res),
        resolved_ca_atoms=len(ca_coords),
        missing_residues=missing,
        center_of_mass=com,
        radius_of_gyration_angstroms=rg,
        extracted_sequence=seq_1letter,
        warnings=warnings,
    )


def parse_pdb_file(source: Union[Path, str, bytes]) -> StructureMetadata:
    """Safely loads and parses a PDB file."""
    if isinstance(source, bytes):
        validate_file_size(source)
        text = source.decode("utf-8", errors="replace")
    else:
        path = Path(source)
        validate_file_size(path)
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()

    return parse_pdb_content(text)

"""
Protein structure analysis module.
"""

from enzyscope.structures.parsers import (
    StructureMetadata,
    StructureResidue,
    parse_pdb_content,
    parse_pdb_file,
)

__all__ = [
    "StructureMetadata",
    "StructureResidue",
    "parse_pdb_content",
    "parse_pdb_file",
]

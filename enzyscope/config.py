"""
Application configuration for EnzyScope.
Supports local execution, configurable data directories, and security parameters.
"""

import os
from pathlib import Path
from pydantic import BaseModel, Field


class Settings(BaseModel):
    APP_NAME: str = "EnzyScope"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "local"
    RANDOM_SEED: int = 42

    # Storage paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    DB_PATH: Path = DATA_DIR / "enzyscope.db"
    EXPORTS_DIR: Path = DATA_DIR / "exports"
    UPLOADS_DIR: Path = DATA_DIR / "uploads"

    # Security settings
    MAX_UPLOAD_SIZE_BYTES: int = 15 * 1024 * 1024  # 15 MB
    ALLOWED_EXTENSIONS: set[str] = {".csv", ".tsv", ".txt", ".fasta", ".fa", ".pdb", ".cif"}
    PREVENT_CSV_FORMULA_INJECTION: bool = True

    # Database
    SQL_ECHO: bool = False

    def init_directories(self) -> None:
        """Ensure all required data directories exist."""
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
        self.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.init_directories()

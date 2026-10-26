"""
Secure logging utilities with redaction of sensitive tokens and personal data.
"""

import logging
import re
from typing import Any

SENSITIVE_PATTERNS = [
    re.compile(r"bearer\s+[a-zA-Z0-9_\-\.]+", re.IGNORECASE),
    re.compile(r"api[_\-]?key\s*[:=]\s*[a-zA-Z0-9_\-]+", re.IGNORECASE),
    re.compile(r"password\s*[:=]\s*[^,\s]+", re.IGNORECASE),
]


class RedactingFormatter(logging.Formatter):
    """Custom log formatter that scrubs credentials and sensitive headers."""

    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for pattern in SENSITIVE_PATTERNS:
            msg = pattern.sub("[REDACTED_CREDENTIAL]", msg)
        return msg


def get_logger(name: str = "enzyscope") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = RedactingFormatter("[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

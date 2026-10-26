"""
Custom domain and scientific exceptions for EnzyScope.
"""

class EnzyScopeException(Exception):
    """Base exception for all EnzyScope domain errors."""
    pass


class IncomparableAssaysError(EnzyScopeException):
    """Raised when an attempt is made to compare observations from incompatible assays."""
    pass


class IncompatibleUnitsError(EnzyScopeException):
    """Raised when measurements have conflicting or non-convertible units."""
    pass


class InvalidSequenceError(EnzyScopeException):
    """Raised when an amino-acid sequence contains invalid characters or malformed headers."""
    pass


class MutationAnnotationMismatchError(EnzyScopeException):
    """Raised when a specified mutation does not match reference sequence residues."""
    pass


class InsufficientReplicatesError(EnzyScopeException):
    """Raised when replicate count is inadequate for reliable statistical estimation."""
    pass


class FailedControlsError(EnzyScopeException):
    """Raised when assay controls fail validity criteria."""
    pass


class ConfoundedBatchError(EnzyScopeException):
    """Raised when candidate comparisons are confounded by batch-level artifacts."""
    pass


class SecurityValidationError(EnzyScopeException):
    """Raised when file upload or input violates security policies."""
    pass

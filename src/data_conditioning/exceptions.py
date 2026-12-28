"""Custom exceptions for data conditioning."""


class ConditioningError(Exception):
    """Base exception for all data conditioning errors."""


class ValidationError(ConditioningError):
    """Raised when CSV structure does not match the column specification."""


class EnrichmentError(ConditioningError):
    """Raised when enrichment from the external service fails."""

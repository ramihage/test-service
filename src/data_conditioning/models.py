"""Data models for data conditioning."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ColumnSpec:
    """Definition of a single expected CSV column."""

    name: str
    type: str = "str"
    required: bool = True


@dataclass
class EnrichmentConfig:
    """Configuration for enrichment from an internal service.

    Credentials are retrieved from Conjur OSS, not provided here.
    The service URL is configured via environment variable.
    """

    join_column: str
    field_mapping: dict[str, str]  # external_field -> output_column


@dataclass
class QuarantinedRow:
    """A row that failed validation, with error reasons."""

    row: dict[str, Any]
    errors: list[str]


@dataclass
class ConditioningResult:
    """Result of data conditioning."""

    valid_rows: list[dict[str, Any]]
    quarantined_rows: list[QuarantinedRow]
    stats: dict[str, int] = field(default_factory=dict)

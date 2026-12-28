"""Core data conditioning orchestration."""

from typing import Any

from data_conditioning.models import (
    ColumnSpec,
    EnrichmentConfig,
    ConditioningResult,
)
from data_conditioning.validation import validate_csv
from data_conditioning.enrichment import enrich_rows


def condition_csv(
    csv_content: str,
    column_specs: list[ColumnSpec],
    enrich_config: EnrichmentConfig | None = None,
) -> ConditioningResult:
    """Condition a CSV file: validate, optionally enrich, quarantine invalid rows.

    Args:
        csv_content: Raw CSV string content
        column_specs: List of ColumnSpec defining expected schema
        enrich_config: Optional enrichment configuration. If None, no enrichment.

    Returns:
        ConditioningResult with valid_rows, quarantined_rows, and stats.

    Raises:
        ValidationError: If CSV header doesn't match column specs.
        EnrichmentError: If enrichment configuration is invalid.
    """
    valid_rows, quarantined_rows = validate_csv(csv_content, column_specs)

    if enrich_config is not None and valid_rows:
        valid_rows = enrich_rows(valid_rows, enrich_config)

    stats = {
        "total_rows": len(valid_rows) + len(quarantined_rows),
        "valid_rows": len(valid_rows),
        "quarantined_rows": len(quarantined_rows),
    }

    return ConditioningResult(
        valid_rows=valid_rows,
        quarantined_rows=quarantined_rows,
        stats=stats,
    )

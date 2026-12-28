"""Schema validation for CSV data."""

import csv
import io
from typing import Any

from data_conditioning.models import ColumnSpec, QuarantinedRow
from data_conditioning.exceptions import ValidationError


def validate_header(
    header: list[str],
    column_specs: list[ColumnSpec],
) -> list[str]:
    """Validate CSV header against column specifications.

    Returns list of error messages. Empty list means valid.
    """
    errors = []
    expected_names = [cs.name for cs in column_specs]

    if header != expected_names:
        errors.append(
            f"Header mismatch. Expected {expected_names}, got {header}"
        )

    return errors


def validate_row(
    row: dict[str, Any],
    column_specs: list[ColumnSpec],
) -> list[str]:
    """Validate a single data row against column specifications.

    Returns list of error messages. Empty list means valid.
    """
    errors = []

    for cs in column_specs:
        value = row.get(cs.name)

        if cs.required and (value is None or value == ""):
            errors.append(f"Column '{cs.name}' is required but missing")

        if value is not None and value != "":
            if cs.type == "int":
                try:
                    int(value)
                except (ValueError, TypeError):
                    errors.append(
                        f"Column '{cs.name}' must be int, got '{value}'"
                    )
            elif cs.type == "float":
                try:
                    float(value)
                except (ValueError, TypeError):
                    errors.append(
                        f"Column '{cs.name}' must be float, got '{value}'"
                    )

    return errors


def validate_csv(
    csv_content: str,
    column_specs: list[ColumnSpec],
) -> tuple[list[dict[str, Any]], list[QuarantinedRow]]:
    """Validate entire CSV content.

    Returns (valid_rows, quarantined_rows).
    """
    reader = csv.DictReader(io.StringIO(csv_content))
    header_errors = validate_header(reader.fieldnames or [], column_specs)

    if header_errors:
        raise ValidationError("; ".join(header_errors))

    valid_rows = []
    quarantined_rows = []

    for row in reader:
        errors = validate_row(row, column_specs)
        if errors:
            quarantined_rows.append(
                QuarantinedRow(row=row, errors=errors)
            )
        else:
            valid_rows.append(row)

    return valid_rows, quarantined_rows

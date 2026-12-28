"""Quarantine output for invalid rows."""

import csv
import io
from typing import Any

from data_conditioning.models import QuarantinedRow


def quarantined_to_csv(quarantined_rows: list[QuarantinedRow]) -> str:
    """Convert quarantined rows to CSV format with error annotations.

    Output format: original columns + `_errors` column containing
    semicolon-separated error messages.
    """
    if not quarantined_rows:
        return ""

    # Collect all original column names from first row
    original_columns = list(quarantined_rows[0].row.keys())
    output_columns = original_columns + ["_errors"]

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=output_columns)
    writer.writeheader()

    for qr in quarantined_rows:
        row_out = dict(qr.row)
        row_out["_errors"] = "; ".join(qr.errors)
        writer.writerow(row_out)

    return output.getvalue()

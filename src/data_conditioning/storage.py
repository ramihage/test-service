"""Result file storage for conditioning outputs."""

import csv
import io
import os
from pathlib import Path
from typing import Any

from data_conditioning.models import ConditioningResult
from data_conditioning.quarantine import quarantined_to_csv


def _rows_to_csv(rows: list[dict[str, Any]]) -> str:
    """Convert list of row dicts to CSV string."""
    if not rows:
        return ""

    fieldnames = list(rows[0].keys())
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def save_results(
    result: ConditioningResult,
    job_id: str,
    storage_dir: str,
) -> dict[str, str]:
    """Save conditioning results to CSV files.

    Creates a subdirectory for the job, writes valid rows to valid.csv
    and quarantined rows to quarantine.csv (if any).

    Returns dict with 'valid_url' and optionally 'quarantine_url'.
    """
    job_dir = Path(storage_dir) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    urls = {}

    valid_csv = _rows_to_csv(result.valid_rows)
    valid_path = job_dir / "valid.csv"
    valid_path.write_text(valid_csv)
    urls["valid_url"] = f"{job_id}/valid.csv"

    if result.quarantined_rows:
        quarantine_csv = quarantined_to_csv(result.quarantined_rows)
        quarantine_path = job_dir / "quarantine.csv"
        quarantine_path.write_text(quarantine_csv)
        urls["quarantine_url"] = f"{job_id}/quarantine.csv"

    return urls

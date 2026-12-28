"""Tests for result file storage."""

import os
import tempfile
from pathlib import Path

import pytest

from data_conditioning.models import ConditioningResult, QuarantinedRow
from data_conditioning.storage import save_results


@pytest.fixture
def temp_storage_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


def test_save_results_creates_valid_file(temp_storage_dir):
    result = ConditioningResult(
        valid_rows=[{"id": "1", "name": "Alice"}, {"id": "2", "name": "Bob"}],
        quarantined_rows=[],
        stats={"total_rows": 2, "valid_rows": 2, "quarantined_rows": 0},
    )

    urls = save_results(result, job_id="test-job-123", storage_dir=temp_storage_dir)

    assert "valid_url" in urls
    assert urls["valid_url"].endswith("test-job-123/valid.csv")

    valid_file = Path(temp_storage_dir) / "test-job-123" / "valid.csv"
    assert valid_file.exists()
    content = valid_file.read_text()
    assert "id,name" in content
    assert "Alice" in content
    assert "Bob" in content


def test_save_results_creates_quarantine_file(temp_storage_dir):
    result = ConditioningResult(
        valid_rows=[{"id": "1", "name": "Alice"}],
        quarantined_rows=[
            QuarantinedRow(row={"id": "bad", "name": "Bob"}, errors=["id must be int"]),
        ],
        stats={"total_rows": 2, "valid_rows": 1, "quarantined_rows": 1},
    )

    urls = save_results(result, job_id="test-job-456", storage_dir=temp_storage_dir)

    assert "quarantine_url" in urls
    assert urls["quarantine_url"].endswith("test-job-456/quarantine.csv")

    quarantine_file = Path(temp_storage_dir) / "test-job-456" / "quarantine.csv"
    assert quarantine_file.exists()
    content = quarantine_file.read_text()
    assert "_errors" in content
    assert "id must be int" in content


def test_save_results_no_quarantine_file_when_empty(temp_storage_dir):
    result = ConditioningResult(
        valid_rows=[{"id": "1", "name": "Alice"}],
        quarantined_rows=[],
        stats={"total_rows": 1, "valid_rows": 1, "quarantined_rows": 0},
    )

    urls = save_results(result, job_id="test-job-789", storage_dir=temp_storage_dir)

    assert "quarantine_url" not in urls or urls.get("quarantine_url") is None

    quarantine_file = Path(temp_storage_dir) / "test-job-789" / "quarantine.csv"
    assert not quarantine_file.exists()


def test_save_results_creates_directory(temp_storage_dir):
    result = ConditioningResult(
        valid_rows=[{"id": "1", "name": "Alice"}],
        quarantined_rows=[],
        stats={"total_rows": 1, "valid_rows": 1, "quarantined_rows": 0},
    )

    job_dir = Path(temp_storage_dir) / "new-job"
    assert not job_dir.exists()

    save_results(result, job_id="new-job", storage_dir=temp_storage_dir)

    assert job_dir.exists()
    assert (job_dir / "valid.csv").exists()

"""Tests for quarantine output."""

from data_conditioning.models import QuarantinedRow
from data_conditioning.quarantine import quarantined_to_csv


def test_quarantined_to_csv_empty():
    result = quarantined_to_csv([])
    assert result == ""


def test_quarantined_to_csv_single_row():
    qr = QuarantinedRow(
        row={"id": "1", "name": "Alice"},
        errors=["name is required"],
    )
    result = quarantined_to_csv([qr])
    assert "id,name,_errors" in result
    assert "Alice" in result
    assert "name is required" in result


def test_quarantined_to_csv_multiple_rows():
    rows = [
        QuarantinedRow(row={"id": "1", "name": "Alice"}, errors=["err1"]),
        QuarantinedRow(row={"id": "2", "name": "Bob"}, errors=["err2", "err3"]),
    ]
    result = quarantined_to_csv(rows)
    lines = result.strip().split("\n")
    assert len(lines) == 3  # header + 2 rows
    assert "err1" in lines[1]
    assert "err2; err3" in lines[2]

"""Tests for schema validation."""

import pytest

from data_conditioning.models import ColumnSpec
from data_conditioning.validation import (
    validate_header,
    validate_row,
    validate_csv,
)
from data_conditioning.exceptions import ValidationError


SPECs = [
    ColumnSpec(name="id", type="int", required=True),
    ColumnSpec(name="name", type="str", required=True),
    ColumnSpec(name="age", type="int", required=False),
]


def test_validate_header_valid():
    errors = validate_header(["id", "name", "age"], SPECs)
    assert errors == []


def test_validate_header_mismatch():
    errors = validate_header(["id", "name"], SPECs)
    assert len(errors) > 0
    assert "Header mismatch" in errors[0]


def test_validate_row_valid():
    row = {"id": "1", "name": "Alice", "age": "30"}
    errors = validate_row(row, SPECs)
    assert errors == []


def test_validate_row_missing_required():
    row = {"id": "1", "name": "", "age": "30"}
    errors = validate_row(row, SPECs)
    assert len(errors) > 0
    assert any("required" in e for e in errors)


def test_validate_row_invalid_type():
    row = {"id": "not-an-int", "name": "Alice", "age": "30"}
    errors = validate_row(row, SPECs)
    assert len(errors) > 0
    assert any("int" in e for e in errors)


def test_validate_csv_all_valid():
    csv_content = "id,name,age\n1,Alice,30\n2,Bob,25\n"
    valid, quarantined = validate_csv(csv_content, SPECs)
    assert len(valid) == 2
    assert len(quarantined) == 0


def test_validate_csv_with_quarantine():
    csv_content = "id,name,age\n1,Alice,30\nnot-int,Bob,25\n3,,40\n"
    valid, quarantined = validate_csv(csv_content, SPECs)
    assert len(valid) == 1
    assert len(quarantined) == 2


def test_validate_csv_header_mismatch_raises():
    csv_content = "wrong,header\n1,2\n"
    with pytest.raises(ValidationError):
        validate_csv(csv_content, SPECs)

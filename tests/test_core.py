"""Tests for core conditioning orchestration."""

from unittest.mock import patch

from data_conditioning.core import condition_csv
from data_conditioning.models import ColumnSpec, EnrichmentConfig


SPECS = [
    ColumnSpec(name="id", type="int", required=True),
    ColumnSpec(name="name", type="str", required=True),
]


def test_condition_csv_no_enrichment():
    csv_content = "id,name\n1,Alice\n2,Bob\n"
    result = condition_csv(csv_content, SPECS)

    assert result.stats["total_rows"] == 2
    assert result.stats["valid_rows"] == 2
    assert result.stats["quarantined_rows"] == 0
    assert len(result.valid_rows) == 2
    assert len(result.quarantined_rows) == 0


def test_condition_csv_with_quarantine():
    csv_content = "id,name\n1,Alice\nnot-int,Bob\n"
    result = condition_csv(csv_content, SPECS)

    assert result.stats["total_rows"] == 2
    assert result.stats["valid_rows"] == 1
    assert result.stats["quarantined_rows"] == 1


@patch("data_conditioning.core.enrich_rows")
def test_condition_csv_with_enrichment(mock_enrich):
    mock_enrich.return_value = [
        {"id": "1", "name": "Alice", "full_name": "Alice Smith"}
    ]

    csv_content = "id,name\n1,Alice\n"
    enrich_config = EnrichmentConfig(
        join_column="id",
        field_mapping={"external_name": "full_name"},
    )

    result = condition_csv(csv_content, SPECS, enrich_config)

    mock_enrich.assert_called_once()
    assert result.valid_rows[0]["full_name"] == "Alice Smith"


@patch("data_conditioning.core.enrich_rows")
def test_condition_csv_enrichment_skips_when_no_valid_rows(mock_enrich):
    csv_content = "id,name\nnot-int,Bob\n"
    enrich_config = EnrichmentConfig(
        join_column="id",
        field_mapping={"external_name": "full_name"},
    )

    result = condition_csv(csv_content, SPECS, enrich_config)

    mock_enrich.assert_not_called()
    assert result.stats["valid_rows"] == 0
    assert result.stats["quarantined_rows"] == 1

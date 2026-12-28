"""Tests for enrichment."""

import pytest
from unittest.mock import patch, MagicMock

from data_conditioning.models import EnrichmentConfig
from data_conditioning.enrichment import enrich_rows, _fetch_enrichment
from data_conditioning.exceptions import EnrichmentError


CONFIG = EnrichmentConfig(
    join_column="id",
    field_mapping={"external_name": "full_name", "external_email": "email"},
)


def test_enrich_rows_missing_service_url():
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(EnrichmentError, match="ENRICHMENT_SERVICE_URL"):
            enrich_rows([{"id": "1"}], CONFIG)


@patch("data_conditioning.enrichment.get_conjur_token")
@patch("data_conditioning.enrichment.httpx.get")
def test_enrich_rows_success(mock_get, mock_token):
    mock_token.return_value = "test-token"
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "external_name": "Alice Smith",
        "external_email": "alice@example.com",
    }
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    with patch.dict("os.environ", {"ENRICHMENT_SERVICE_URL": "http://test"}):
        rows = [{"id": "1", "name": "Alice"}]
        result = enrich_rows(rows, CONFIG)

    assert result[0]["full_name"] == "Alice Smith"
    assert result[0]["email"] == "alice@example.com"


@patch("data_conditioning.enrichment.get_conjur_token")
@patch("data_conditioning.enrichment.httpx.get")
def test_enrich_rows_missing_data_fills_null(mock_get, mock_token):
    mock_token.return_value = "test-token"
    mock_response = MagicMock()
    mock_response.json.return_value = {}
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    with patch.dict("os.environ", {"ENRICHMENT_SERVICE_URL": "http://test"}):
        rows = [{"id": "1", "name": "Alice"}]
        result = enrich_rows(rows, CONFIG)

    assert result[0]["full_name"] is None
    assert result[0]["email"] is None


@patch("data_conditioning.enrichment.get_conjur_token")
@patch("data_conditioning.enrichment.httpx.get")
def test_fetch_enrichment_retry_on_failure(mock_get, mock_token):
    import httpx
    mock_token.return_value = "test-token"
    mock_get.side_effect = [
        httpx.ConnectError("Connection error"),
        httpx.ConnectError("Connection error"),
        MagicMock(
            json=lambda: {"external_name": "Bob", "external_email": "bob@x.com"},
            raise_for_status=lambda: None,
        ),
    ]

    result = _fetch_enrichment(
        "http://test", "token", "id", "1",
        CONFIG.field_mapping, max_retries=3,
    )

    assert result["full_name"] == "Bob"

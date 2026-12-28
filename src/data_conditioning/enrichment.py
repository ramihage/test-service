"""Enrichment from internal services via Conjur OSS credentials."""

import os
import time
from typing import Any

import httpx

from data_conditioning.models import EnrichmentConfig
from data_conditioning.exceptions import EnrichmentError


def get_conjur_token() -> str:
    """Retrieve authentication token from Conjur OSS.

    Uses environment variables for Conjur configuration:
    - CONJUR_URL: Conjur server URL
    - CONJUR_ACCOUNT: Conjur account name
    - CONJUR_LOGIN: Login/username
    - CONJUR_API_KEY: API key for authentication
    """
    # Placeholder: actual Conjur OSS integration requires the conjur API client.
    # Credentials are retrieved from Conjur, never stored in the service.
    conjur_url = os.environ.get("CONJUR_URL")
    api_key = os.environ.get("CONJUR_API_KEY")

    if not conjur_url or not api_key:
        raise EnrichmentError(
            "Conjur OSS not configured. Set CONJUR_URL and CONJUR_API_KEY."
        )

    # TODO: Implement actual Conjur OSS authentication flow.
    # The conjur-api-python client handles this.
    return "placeholder-token"


def enrich_rows(
    rows: list[dict[str, Any]],
    config: EnrichmentConfig,
    max_retries: int = 3,
) -> list[dict[str, Any]]:
    """Enrich rows by querying the internal service.

    For each row, queries the enrichment service using the join_column value,
    then appends mapped fields to the row. Missing data is filled with null.
    Failed lookups are retried with backoff.
    """
    service_url = os.environ.get("ENRICHMENT_SERVICE_URL")
    if not service_url:
        raise EnrichmentError(
            "ENRICHMENT_SERVICE_URL environment variable not set."
        )

    token = get_conjur_token()
    enriched_rows = []

    for row in rows:
        join_value = row.get(config.join_column)
        if join_value is None:
            enriched_rows.append(row)
            continue

        enriched = _fetch_enrichment(
            service_url, token, config.join_column, join_value,
            config.field_mapping, max_retries,
        )
        row.update(enriched)
        enriched_rows.append(row)

    return enriched_rows


def _fetch_enrichment(
    service_url: str,
    token: str,
    join_column: str,
    join_value: Any,
    field_mapping: dict[str, str],
    max_retries: int,
) -> dict[str, Any]:
    """Fetch enrichment data for a single join value with retry/backoff."""
    url = f"{service_url}/lookup/{join_column}/{join_value}"
    headers = {"Authorization": f"Bearer {token}"}

    for attempt in range(max_retries):
        try:
            response = httpx.get(url, headers=headers, timeout=10.0)
            response.raise_for_status()
            data = response.json()

            # Apply field mapping: external_field -> output_column
            mapped = {}
            for external_field, output_column in field_mapping.items():
                mapped[output_column] = data.get(external_field)

            return mapped

        except (httpx.HTTPError, httpx.TimeoutException):
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
            else:
                # After all retries, return null-filled mapping
                return {col: None for col in field_mapping.values()}

    return {col: None for col in field_mapping.values()}

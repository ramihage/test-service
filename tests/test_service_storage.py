"""Tests for service integration with result storage."""

import base64
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from service.app import create_app


@pytest.fixture
def client():
    app = create_app()
    return TestClient(app)


def make_auth_header(username: str, password: str) -> dict:
    credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {credentials}"}


@patch("service.app.authenticateldap")
def test_condition_returns_real_file_urls(mock_auth, client):
    """The /condition endpoint should save results to disk and return real URLs."""
    mock_auth.return_value = True

    with tempfile.TemporaryDirectory() as tmpdir:
        with patch.dict("os.environ", {"RESULTS_STORAGE_DIR": tmpdir}):
            response = client.post(
                "/condition",
                json={
                    "csv_content": "id,name\n1,Alice\n2,Bob\n",
                    "column_specs": [
                        {"name": "id", "type": "int", "required": True},
                        {"name": "name", "type": "str", "required": True},
                    ],
                },
                headers=make_auth_header("user", "pass"),
            )

            assert response.status_code == 200
            data = response.json()

            # URLs should point to actual saved files
            assert data["result_url"].endswith("/valid.csv")
            assert data["quarantine_url"] is None  # No quarantined rows

            # Verify the file was actually created
            # Extract job_id from the URL path
            result_path = Path(tmpdir) / data["result_url"]
            assert result_path.exists()
            content = result_path.read_text()
            assert "Alice" in content
            assert "Bob" in content


@patch("service.app.authenticateldap")
def test_condition_with_quarantine_returns_quarantine_url(mock_auth, client):
    """When rows are quarantined, both valid and quarantine URLs should be returned."""
    mock_auth.return_value = True

    with tempfile.TemporaryDirectory() as tmpdir:
        with patch.dict("os.environ", {"RESULTS_STORAGE_DIR": tmpdir}):
            response = client.post(
                "/condition",
                json={
                    "csv_content": "id,name\n1,Alice\nnot-int,Bob\n",
                    "column_specs": [
                        {"name": "id", "type": "int", "required": True},
                        {"name": "name", "type": "str", "required": True},
                    ],
                },
                headers=make_auth_header("user", "pass"),
            )

            assert response.status_code == 200
            data = response.json()

            assert data["result_url"].endswith("/valid.csv")
            assert data["quarantine_url"] is not None
            assert data["quarantine_url"].endswith("/quarantine.csv")

            # Verify both files exist
            valid_path = Path(tmpdir) / data["result_url"]
            quarantine_path = Path(tmpdir) / data["quarantine_url"]
            assert valid_path.exists()
            assert quarantine_path.exists()

            quarantine_content = quarantine_path.read_text()
            assert "_errors" in quarantine_content
            assert "int" in quarantine_content

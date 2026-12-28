"""Tests for true async job processing with background tasks."""

import base64
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from service.app import create_app
from service import jobs


@pytest.fixture
def client():
    # Clear jobs between tests
    jobs._jobs.clear()
    app = create_app()
    return TestClient(app)


def make_auth_header(username: str, password: str) -> dict:
    credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {credentials}"}


@patch("service.app.authenticateldap")
def test_async_returns_immediately_with_processing_status(mock_auth, client):
    """POST /condition/async should return a job ID with 'processing' status."""
    mock_auth.return_value = True

    with tempfile.TemporaryDirectory() as tmpdir:
        with patch.dict("os.environ", {"RESULTS_STORAGE_DIR": tmpdir}):
            response = client.post(
                "/condition/async",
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
            assert "job_id" in data
            # Should be processing or completed (background may run fast in tests)
            assert data["status"] in ("processing", "completed")


@patch("service.app.authenticateldap")
def test_async_job_completes_and_produces_files(mock_auth, client):
    """After the background task runs, the job should be completed with file URLs."""
    mock_auth.return_value = True

    with tempfile.TemporaryDirectory() as tmpdir:
        with patch.dict("os.environ", {"RESULTS_STORAGE_DIR": tmpdir}):
            # Submit async job
            response = client.post(
                "/condition/async",
                json={
                    "csv_content": "id,name\n1,Alice\nnot-int,Bob\n",
                    "column_specs": [
                        {"name": "id", "type": "int", "required": True},
                        {"name": "name", "type": "str", "required": True},
                    ],
                },
                headers=make_auth_header("user", "pass"),
            )
            job_id = response.json()["job_id"]

            # Poll until completed (background task should have run)
            for _ in range(10):
                status_response = client.get(
                    f"/jobs/{job_id}",
                    headers=make_auth_header("user", "pass"),
                )
                job_data = status_response.json()
                if job_data["status"] == "completed":
                    break
                time.sleep(0.1)

            assert job_data["status"] == "completed"
            assert job_data["result_url"] is not None
            assert job_data["result_url"].endswith("/valid.csv")
            assert job_data["quarantine_url"] is not None
            assert job_data["quarantine_url"].endswith("/quarantine.csv")
            assert job_data["stats"]["valid_rows"] == 1
            assert job_data["stats"]["quarantined_rows"] == 1

            # Verify files exist on disk
            valid_path = Path(tmpdir) / job_data["result_url"]
            quarantine_path = Path(tmpdir) / job_data["quarantine_url"]
            assert valid_path.exists()
            assert quarantine_path.exists()


@patch("service.app.authenticateldap")
def test_async_job_failure_is_captured(mock_auth, client):
    """If processing fails, the job status should be 'failed' with error message."""
    mock_auth.return_value = True

    with tempfile.TemporaryDirectory() as tmpdir:
        with patch.dict("os.environ", {"RESULTS_STORAGE_DIR": tmpdir}):
            # Submit with invalid CSV (header mismatch)
            response = client.post(
                "/condition/async",
                json={
                    "csv_content": "wrong,header\n1,2\n",
                    "column_specs": [
                        {"name": "id", "type": "int", "required": True},
                        {"name": "name", "type": "str", "required": True},
                    ],
                },
                headers=make_auth_header("user", "pass"),
            )
            job_id = response.json()["job_id"]

            # Poll until failed
            for _ in range(10):
                status_response = client.get(
                    f"/jobs/{job_id}",
                    headers=make_auth_header("user", "pass"),
                )
                job_data = status_response.json()
                if job_data["status"] == "failed":
                    break
                time.sleep(0.1)

            assert job_data["status"] == "failed"
            assert job_data["error"] is not None


def test_process_csv_job_function_directly():
    """The background task function should process CSV and update job state."""
    from service.app import process_csv_job

    with tempfile.TemporaryDirectory() as tmpdir:
        with patch.dict("os.environ", {"RESULTS_STORAGE_DIR": tmpdir}):
            job_id = jobs.create_job()
            jobs.update_job(job_id, status="processing")

            column_specs = [
                {"name": "id", "type": "int", "required": True},
                {"name": "name", "type": "str", "required": True},
            ]

            process_csv_job(
                job_id=job_id,
                csv_content="id,name\n1,Alice\n2,Bob\n",
                column_specs=column_specs,
                enrich_config=None,
            )

            job = jobs.get_job(job_id)
            assert job["status"] == "completed"
            assert job["urls"]["valid_url"].endswith("/valid.csv")
            assert job["result"].stats["valid_rows"] == 2

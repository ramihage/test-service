"""Tests for the FastAPI service."""

import base64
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
def test_condition_success(mock_auth, client):
    mock_auth.return_value = True

    response = client.post(
        "/condition",
        json={
            "csv_content": "id,name\n1,Alice\n",
            "column_specs": [
                {"name": "id", "type": "int", "required": True},
                {"name": "name", "type": "str", "required": True},
            ],
        },
        headers=make_auth_header("user", "pass"),
    )

    assert response.status_code == 200
    data = response.json()
    assert "result_url" in data
    assert data["stats"]["valid_rows"] == 1


@patch("service.app.authenticateldap")
def test_condition_invalid_credentials(mock_auth, client):
    mock_auth.return_value = False

    response = client.post(
        "/condition",
        json={
            "csv_content": "id,name\n1,Alice\n",
            "column_specs": [{"name": "id"}, {"name": "name"}],
        },
        headers=make_auth_header("user", "wrong"),
    )

    assert response.status_code == 401


def test_condition_missing_auth(client):
    response = client.post(
        "/condition",
        json={
            "csv_content": "id,name\n1,Alice\n",
            "column_specs": [{"name": "id"}, {"name": "name"}],
        },
    )

    assert response.status_code == 422  # Missing Authorization header


@patch("service.app.authenticateldap")
def test_async_condition(mock_auth, client):
    mock_auth.return_value = True

    response = client.post(
        "/condition/async",
        json={
            "csv_content": "id,name\n1,Alice\n",
            "column_specs": [{"name": "id"}, {"name": "name"}],
        },
        headers=make_auth_header("user", "pass"),
    )

    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert data["status"] in ("completed", "processing")


@patch("service.app.authenticateldap")
def test_get_job_status(mock_auth, client):
    mock_auth.return_value = True

    # Create a job first
    create_response = client.post(
        "/condition/async",
        json={
            "csv_content": "id,name\n1,Alice\n",
            "column_specs": [{"name": "id"}, {"name": "name"}],
        },
        headers=make_auth_header("user", "pass"),
    )
    job_id = create_response.json()["job_id"]

    # Poll for status
    status_response = client.get(
        f"/jobs/{job_id}",
        headers=make_auth_header("user", "pass"),
    )

    assert status_response.status_code == 200
    data = status_response.json()
    assert data["job_id"] == job_id


@patch("service.app.authenticateldap")
def test_get_nonexistent_job(mock_auth, client):
    mock_auth.return_value = True

    response = client.get(
        "/jobs/nonexistent-job-id",
        headers=make_auth_header("user", "pass"),
    )

    assert response.status_code == 404

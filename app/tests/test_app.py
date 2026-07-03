"""
Unit tests for AWS DevOps Platform Flask API
Tests all 3 endpoints using Flask's built-in test client
"""

import os
import sys

import pytest

# Add the app directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# -----------------------------------------------------------------------
# ENVIRONMENT GUARD — must run BEFORE `from app import app`
#
# app.py writes a JSON snapshot to S3 on every /info call, but ONLY when
# ENVIRONMENT == "production". This guard hard-sets the variable to
# "testing" so the S3 branch is never entered during the test run.
#
# Why `os.environ["ENVIRONMENT"] = "testing"` and NOT `setdefault`:
#   setdefault() only sets the variable if it is NOT already present.
#   If a developer runs `ENVIRONMENT=production pytest tests/` (or if CI
#   somehow inherits the variable), setdefault would leave it as
#   "production", causing boto3 to attempt a real AWS call, which would
#   fail with NoCredentialsError and break all /info tests.
#   A direct assignment guarantees the value is always "testing",
#   regardless of what the shell environment contains.
#
# Result:
#   - No boto3 AWS calls during tests
#   - No AWS credentials required on the test runner
#   - No mocking of boto3 needed
#   - /info tests still exercise the full endpoint code path and assert
#     that s3_snapshot.uploaded == False with the correct reason string
# -----------------------------------------------------------------------
os.environ["ENVIRONMENT"] = "testing"

from app import app  # noqa: E402


@pytest.fixture
def client():
    """Create a test client for the Flask app."""
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_returns_200(client):
    """GET / should return HTTP 200 with running status."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "running"
    assert data["app"] == "aws-devops-platform"


def test_health_returns_healthy(client):
    """GET /health should return HTTP 200 with healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_info_returns_version(client):
    """GET /info should return HTTP 200 with version and S3 snapshot fields."""
    response = client.get("/info")
    assert response.status_code == 200
    data = response.get_json()
    assert data["version"] == "1.0.0"
    assert data["app"] == "aws-devops-platform"
    # In non-production the snapshot is skipped — verify the field is present
    # and correctly reports the reason rather than silently omitting it.
    assert "s3_snapshot" in data
    assert data["s3_snapshot"]["uploaded"] is False
    assert "non-production" in data["s3_snapshot"]["reason"]

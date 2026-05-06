"""
Async test suite for FastAPI app and async DB.
"""

import pytest
from fastapi import status
from app import app
from fastapi.testclient import TestClient


import os
import pytest

def test_index_route():
    # Skip this test if running with placeholder DB credentials
    db_url = os.environ.get("DATABASE_URL", "postgresql+asyncpg://myuser:mypassword@localhost/mydatabase")
    if "myuser" in db_url or "mypassword" in db_url or "mydatabase" in db_url:
        pytest.skip("Skipping DB-dependent test: no real database configured.")
    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == status.HTTP_200_OK
        assert "text/html" in response.headers["content-type"]

# Add more async tests for endpoints as needed

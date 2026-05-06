import pytest
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

import os
import pytest

def test_index():
    db_url = os.environ.get("DATABASE_URL", "postgresql+asyncpg://myuser:mypassword@localhost/mydatabase")
    if "myuser" in db_url or "mypassword" in db_url or "mydatabase" in db_url:
        pytest.skip("Skipping DB-dependent test: no real database configured.")
    response = client.get("/")
    assert response.status_code in (200, 422)

def test_openapi():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["openapi"].startswith("3.")

def test_docs():
    response = client.get("/docs")
    assert response.status_code == 200

def test_site_manager_template():
    response = client.get("/site-manager/template.csv")
    assert response.status_code in (200, 422)

def test_internal_appraisal():
    db_url = os.environ.get("DATABASE_URL", "postgresql+asyncpg://myuser:mypassword@localhost/mydatabase")
    if "myuser" in db_url or "mypassword" in db_url or "mydatabase" in db_url:
        pytest.skip("Skipping DB-dependent test: no real database configured.")
    response = client.get("/internal-appraisal?carrier_id=test")
    assert response.status_code in (200, 303, 422)

def test_gamma_generate():
    response = client.post("/gamma-generate", json={"deck_text": "test"})
    assert response.status_code in (200, 422)

def test_manual_paste():
    db_url = os.environ.get("DATABASE_URL", "postgresql+asyncpg://myuser:mypassword@localhost/mydatabase")
    if "myuser" in db_url or "mypassword" in db_url or "mydatabase" in db_url:
        pytest.skip("Skipping DB-dependent test: no real database configured.")
    response = client.post("/manual-paste", data={"carrier_id": "test", "pasted_content": "test", "paste_origin": "failure"})
    assert response.status_code in (200, 303, 422)

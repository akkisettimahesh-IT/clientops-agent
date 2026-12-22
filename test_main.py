import os
import tempfile

os.environ["CLIENTOPS_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_invoice_with_tax_is_auto_approved():
    response = client.post("/invoices", json={
        "vendor": "ABC Supplies", "invoice_number": "INV-1001",
        "date": "2026-12-21", "total": 250.50, "tax": 11.93,
    })
    assert response.status_code == 200
    assert response.json()["saved"]["status"] == "auto_approved"

def test_invoice_without_tax_needs_review():
    response = client.post("/invoices", json={
        "vendor": "XYZ Rentals", "invoice_number": "INV-2001",
        "date": "2026-12-21", "total": 180, "tax": 0,
    })
    assert response.status_code == 200
    assert response.json()["saved"]["status"] == "needs_review"

def test_duplicate_invoice_is_rejected():
    payload = {
        "vendor": "Dup Co", "invoice_number": "INV-3001",
        "date": "2026-12-21", "total": 100, "tax": 5,
    }
    assert client.post("/invoices", json=payload).status_code == 200
    assert client.post("/invoices", json=payload).status_code == 409
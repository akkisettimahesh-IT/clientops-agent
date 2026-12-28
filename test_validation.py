import pytest
from main import Invoice
from validation import validate_business_rules, score_invoice

def make_invoice(tax):
    return Invoice(vendor="ABC Plumbing", invoice_number="INV-1",
                   date="2026-12-28", total=100, tax=tax)

def test_tax_more_than_total_raises():
    with pytest.raises(ValueError):
        validate_business_rules(make_invoice(tax=150))

def test_with_tax_auto_approved():
    confidence, status = score_invoice(make_invoice(tax=5))
    assert confidence == 0.95
    assert status == "auto_approved"

def test_no_tax_needs_review():
    confidence, status = score_invoice(make_invoice(tax=0))
    assert confidence == 0.70
    assert status == "needs_review"
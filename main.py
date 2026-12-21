from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

app = FastAPI(title="ClientOps Agent Platform")

class Invoice(BaseModel):
    vendor: str
    invoice_number: str
    date: str
    total: float
    tax: float = 0

    @field_validator("total")
    @classmethod
    def total_must_be_positive(cls, value):
        if value <= 0:
            raise ValueError("total must be greater than 0")
        return value

    @field_validator("tax")
    @classmethod
    def tax_cannot_be_negative(cls, value):
        if value < 0:
            raise ValueError("tax cannot be negative")
        return value

invoices = []

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/invoices")
def list_invoices():
    return {"count": len(invoices), "invoices": invoices}

@app.post("/invoices")
def create_invoice(invoice: Invoice):
    if invoice.tax > invoice.total:
        raise HTTPException(status_code=422, detail="tax cannot be more than total")
    for saved in invoices:
        if (saved["vendor"].lower() == invoice.vendor.lower()
                and saved["invoice_number"] == invoice.invoice_number):
            raise HTTPException(status_code=409, detail="duplicate invoice")
    confidence = 0.95 if invoice.tax > 0 else 0.70
    status = "auto_approved" if confidence >= 0.90 else "needs_review"
    record = {**invoice.model_dump(), "confidence": confidence, "status": status}
    invoices.append(record)
    return {"saved": record, "count": len(invoices)}
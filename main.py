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

import json
import urllib.request

class InvoiceText(BaseModel):
    text: str

def extract_with_llm(text):
    prompt = ("Extract invoice fields as JSON only, keys: vendor, invoice_number, date, total, tax. "
              "total and tax are numbers. If tax missing use 0.\nInvoice:\n" + text)
    body = json.dumps({"model": "qwen3:1.7b", "prompt": prompt, "stream": False, "format": "json"}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(json.loads(r.read())["response"])

@app.post("/invoices/extract")
def extract_invoice(payload: InvoiceText):
    try:
        data = extract_with_llm(payload.text)
        invoice = Invoice(**data)

    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Failed to extract invoice: {str(e)}")
    return create_invoice(invoice)

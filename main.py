from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title = "ClientOps Agent Platform")

class Invoice(BaseModel):
    vendor: str
    total: float

invoices = []

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/invoices")
def create_invoice(invoice: Invoice):
    invoices.append(invoice)
    return {"saved": invoice, "count": len(invoices)}

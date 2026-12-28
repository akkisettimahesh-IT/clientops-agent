import json
import os
import sqlite3
import urllib.request
import re
from datetime import datetime
from validation import validate_business_rules, score_invoice

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

app = FastAPI(title="ClientOps Agent Platform")
DB_PATH = os.getenv("CLIENTOPS_DB", "clientops.db")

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
    @field_validator("vendor")
    @classmethod
    def normalize_vendor(cls, value):
         return value.strip().rstrip(".").strip()

    @field_validator("invoice_number")
    @classmethod
    def normalize_invoice_number(cls, value):
        return re.sub(r"^invoice\s*[:#]?\s+", "", value.strip(), flags=re.I).strip()

    @field_validator("date")
    @classmethod
    def normalize_date(cls, value):
        value = value.strip()
        for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%B %d %Y"):
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except ValueError:
                 pass
        return value

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor TEXT NOT NULL,
                invoice_number TEXT NOT NULL,
                date TEXT NOT NULL,
                total REAL NOT NULL,
                tax REAL NOT NULL,
                confidence REAL NOT NULL,
                status TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_invoice_unique
            ON invoices (LOWER(vendor), invoice_number)
        """)

init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/invoices")
def list_invoices():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM invoices ORDER BY id").fetchall()
    invoices = [dict(row) for row in rows]
    return {"count": len(invoices), "invoices": invoices}

@app.post("/invoices")
def create_invoice(invoice: Invoice):
    try:
        validate_business_rules(invoice)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    confidence, status = score_invoice(invoice)
    record = {**invoice.model_dump(), "confidence": confidence, "status": status}
    try:
        with connect() as conn:
            cursor = conn.execute("""
                INSERT INTO invoices
                    (vendor, invoice_number, date, total, tax, confidence, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                record["vendor"], record["invoice_number"], record["date"],
                record["total"], record["tax"], record["confidence"], record["status"],
            ))
            record["id"] = cursor.lastrowid
            count = conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="duplicate invoice")
    return {"saved": record, "count": count}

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
        raise HTTPException(status_code=422, detail=f"extraction failed: {e}")
    return create_invoice(invoice)
# ClientOps Agent Platform

AI agents for a small business: invoices, lead follow-ups, and support
answers — processed by AI, approved by a human.

## Workflows
- Invoice intake: extract, validate, dedupe, human review queue
- Lead follow-up: score, draft, owner approves before sending
- Support drafter: answers from company docs with citations

## Tools
Python, FastAPI, LangGraph, RAG, Power Platform, Azure

## Run locally
pip install -r requirements.txt
uvicorn main:app --reload
Open http://127.0.0.1:8000/docs
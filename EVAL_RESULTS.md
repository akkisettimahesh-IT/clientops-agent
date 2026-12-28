# Eval results
- Date: 2026-12-22
- Model: qwen3:1.7b (local Ollama)
- Cases passed: 7/10
- Field accuracy: 57/60 = 95%
- My prediction before running: 54/60 = 90%
- Wrong fields: date format (December 7, 2026 vs 2026-12-07), vendor trailing period, invoice number prefix (INVOICE INV-E010)
- Lesson: extraction is strong; failures are format normalization, not understanding.
- Next fix: deterministic normalization in code, then rerun same eval.
## Rerun 2026-12-28
- Prediction: 57/60
- Cases passed: 10/10
- Field accuracy: 60/60 = 100%
- Fix: deterministic normalization validators (vendor, invoice_number, date)
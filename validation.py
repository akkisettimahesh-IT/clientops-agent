def validate_business_rules(invoice):
    if invoice.tax > invoice.total:
        raise ValueError("tax cannot be more than total")

def score_invoice(invoice):
    confidence = 0.95 if invoice.tax > 0 else 0.70
    status = "auto_approved" if confidence >= 0.90 else "needs_review"
    return confidence, status
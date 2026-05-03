from __future__ import annotations

import re


class DocumentClassifier:
    def classify(self, text: str) -> str:
        lowered = (text or "").lower()
        if re.search(r"\b(statement\s+of\s+account|account\s+statement|transaction\s+summary)\b", lowered):
            return "bank_statement"
        if re.search(r"\b(tax\s+invoice|invoice\s+(no|number|date)|gstin|eway\s+bill)\b", lowered):
            return "invoice"
        return "generic"

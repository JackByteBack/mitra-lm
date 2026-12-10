import json
import re
from pathlib import Path
from typing import Any


RULES = [
    {
        "rule_id": "LM-001",
        "field": "mrp",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": r"₹?\s*\d+",
        "severity": "high",
        "description": "MRP must be present and contain ₹ or Rs. with digits"
    },
    {
        "rule_id": "LM-002",
        "field": "mrp",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": r"(\d+)",
        "severity": "high",
        "description": "MRP must contain numeric value"
    },
    {
        "rule_id": "LM-003",
        "field": "net_quantity",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": r"\d+\s*(g|kg|ml|L|gm|kilogram|litre|liter)",
        "severity": "high",
        "description": "Net quantity must contain g, kg, ml, or L"
    },
    {
        "rule_id": "LM-004",
        "field": "net_quantity",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": r"[1-9]\d*",
        "severity": "high",
        "description": "Net quantity must be a positive number > 0"
    },
    {
        "rule_id": "LM-005",
        "field": "manufacturer",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": None,
        "severity": "high",
        "description": "Manufacturer/Packer name and address must be present"
    },
    {
        "rule_id": "LM-006",
        "field": "consumer_care",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": r"(\+?\d[\d\s-]{8,}|[\w.-]+@[\w.-]+|www\.|https?://)",
        "severity": "high",
        "description": "Consumer care phone, email, or website must be present"
    },
    {
        "rule_id": "LM-007",
        "field": "date_marking",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": r"(\d{2}/\d{4}|\d{2}/\d{2,4}|Mfg|Manufactured|Best before)",
        "severity": "medium",
        "description": "Date marking (DD/MM/YYYY or MM/YY) must be present"
    },
    {
        "rule_id": "LM-008",
        "field": "product_name",
        "required": True,
        "applicable_categories": ["food", "cosmetics", "consumer_goods", "electronics"],
        "validation": None,
        "severity": "medium",
        "description": "Product common name must be visible"
    },
    {
        "rule_id": "LM-009",
        "field": "country_of_origin",
        "required": False,
        "applicable_categories": ["imported", "electronics"],
        "validation": None,
        "severity": "low",
        "description": "Country of origin required for imported goods"
    },
    {
        "rule_id": "LM-010",
        "field": "unit_price",
        "required": False,
        "applicable_categories": ["food"],
        "validation": r"₹?\s*\d+",
        "severity": "low",
        "description": "Retail sale price required if displayed separately"
    }
]


class RuleEngine:
    def __init__(self):
        self.rules = RULES

    def evaluate(self, declarations: dict, category: str = "food") -> list[dict]:
        findings = []
        for rule in self.rules:
            if "All" not in rule["applicable_categories"] and category not in rule["applicable_categories"]:
                continue

            field_data = declarations.get(rule["field"])
            detected = field_data is not None and field_data.get("value") is not None
            confidence = field_data.get("confidence", 0.0) if field_data else 0.0
            value = field_data.get("value") if field_data else None

            status, reason = self._evaluate_rule(rule, detected, confidence, value)

            findings.append({
                "rule_id": rule["rule_id"],
                "field": rule["field"],
                "detected_value": value,
                "confidence": confidence,
                "status": status,
                "reason": reason,
                "severity": rule["severity"],
                "description": rule["description"]
            })

        return findings

    def _evaluate_rule(self, rule: dict, detected: bool, confidence: float, value: Any) -> tuple[str, str]:
        if not rule["required"] and not detected:
            return "N/A", "Not required for this product category"

        if not detected:
            return "POTENTIAL_NON_COMPLIANCE", f"Required declaration '{rule['field']}' not detected in provided views."

        if confidence < 0.80:
            return "MANUAL_REVIEW", f"Field detected but confidence ({confidence:.0%}) is below threshold. Requires manual verification."

        if rule["validation"]:
            if not re.search(rule["validation"], str(value), re.IGNORECASE):
                return "POTENTIAL_NON_COMPLIANCE", f"Field '{rule['field']}' detected but format is incorrect: '{value}'"

        if confidence >= 0.80:
            return "COMPLIANT", f"Declaration present and validated: '{value}'"

        return "MANUAL_REVIEW", "Unable to fully validate this declaration."


def get_decision_state(status: str) -> dict:
    states = {
        "COMPLIANT": {"emoji": "\U0001f7e2", "label": "COMPLIANT", "color": "green"},
        "MANUAL_REVIEW": {"emoji": "\U0001f7e1", "label": "MANUAL REVIEW", "color": "yellow"},
        "POTENTIAL_NON_COMPLIANCE": {"emoji": "\U0001f534", "label": "POTENTIAL NON-COMPLIANCE", "color": "red"},
        "N/A": {"emoji": "\u26aa", "label": "NOT APPLICABLE", "color": "gray"}
    }
    return states.get(status, {"emoji": "\u2753", "label": "UNKNOWN", "color": "gray"})

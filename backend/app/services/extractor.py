import re
from typing import Optional


class SemanticExtractor:
    """
    Converts raw OCR text detections into structured declaration JSON.
    Uses pattern matching and heuristics (no LLM dependency for MVP).
    """

    FIELD_PATTERNS = {
        "mrp": [
            r"(?:MRP|M\.?R\.?P\.?|Maximum Retail Price)\s*[:\s]*₹?\s*(\d+(?:\.\d{2})?)",
            r"₹\s*(\d+(?:\.\d{2})?)",
            r"Rs\.?\s*(\d+(?:\.\d{2})?)",
        ],
        "net_quantity": [
            r"(?:Net\s*(?:Quantity|Qty|Weight|Contents?)?)\s*[:\s]*(\d+(?:\.\d+)?)\s*(g|kg|gm|ml|L|litre|liter|kilogram|gram)s?\b",
            r"(\d+(?:\.\d+)?)\s*(g|kg|gm|ml|L|litre|liter|kilogram|gram)s?\b",
        ],
        "manufacturer": [
            r"(?:Manufactured?\s*(?:by|at|in)|M(?:fg|fd)\.?\s*(?:by|at)?)\s*[:\s]*(.+?)(?:\n|$)",
            r"(?:Packed?\s*(?:by|for))\s*[:\s]*(.+?)(?:\n|$)",
            r"(?:Produced?\s*(?:by|for))\s*[:\s]*(.+?)(?:\n|$)",
        ],
        "consumer_care": [
            r"(?:Consumer\s*(?:Care|Helpline|Support)?)\s*[:\s]*(.+?)(?:\n|$)",
            r"(?:Customer\s*(?:Care|Support)?)\s*[:\s]*(.+?)(?:\n|$)",
            r"(?:Helpline|Toll\s*Free)\s*[:\s]*(.+?)(?:\n|$)",
            r"(\+?\d[\d\s-]{9,})",
        ],
        "date_marking": [
            r"(?:Mfg|Manufactured|Date\s*of\s*Manufacture|DOM)\s*[:\s]*(\d{2}/\d{2,4})",
            r"(?:Best\s*Before|BB|Exp|Expiry)\s*[:\s]*(\d{2}/\d{2,4})",
            r"(\d{2}/\d{4})",
            r"(\d{2}/\d{2})",
        ],
        "product_name": [
            r"((?:Premium|Gold|Super|Special|Organic)\s+\w+(?:\s+\w+)?)",
        ],
        "country_of_origin": [
            r"(?:Country\s*of\s*Origin|Made\s*in|Product\s*of)\s*[:\s]*(\w[\w\s]*?)(?:\n|$)",
            r"(?:Origin)\s*[:\s]*(\w[\w\s]*?)(?:\n|$)",
        ],
        "unit_price": [
            r"(?:Retail\s*Sale\s*Price|RSP|Unit\s*Price)\s*[:\s]*₹?\s*(\d+(?:\.\d{2})?)",
        ],
    }

    def extract(self, detections: list[dict]) -> dict:
        combined_text = " ".join(d["text"] for d in detections)
        declarations = {}

        for field, patterns in self.FIELD_PATTERNS.items():
            declarations[field] = self._extract_field(field, detections, combined_text, patterns)

        return declarations

    def _extract_field(self, field: str, detections: list[dict], combined_text: str, patterns: list[str]) -> Optional[dict]:
        best_match = None
        best_confidence = 0.0
        best_detection_id = None

        # Search individual detections first (more precise)
        for i, det in enumerate(detections):
            text = det["text"]
            for pattern in patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    value = match.group(0) if match.lastindex == 0 else match.group(0)
                    # Clean up value
                    value = value.strip()
                    if len(value) > 200:
                        value = value[:200]

                    conf = det["confidence"]
                    if conf > best_confidence:
                        best_match = value
                        best_confidence = conf
                        best_detection_id = f"det_{i}"
                    break

        # Fallback to combined text
        if not best_match:
            for pattern in patterns:
                match = re.search(pattern, combined_text, re.IGNORECASE)
                if match:
                    value = match.group(0)
                    value = value.strip()
                    if len(value) > 200:
                        value = value[:200]
                    best_match = value
                    best_confidence = 0.85
                    break

        if best_match:
            return {
                "value": best_match,
                "confidence": round(best_confidence, 3),
                "source_detection_id": best_detection_id
            }
        return None

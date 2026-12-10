Here is the detailed implementation plan for **METROSCAN AI (MITRA-LM)**, structured as a comprehensive `implement.md` file.

This document synthesizes the problem statement, the proposed architecture, and the specific functional requirements into a technical blueprint suitable for the MVP development phase.

```markdown
# MITRA-LM Implementation Plan
## AI-Assisted Legal Metrology Compliance & Inspection System

---

## 1. Project Overview

**Objective:** To develop an AI-assisted platform that transforms package photographs into structured, evidence-backed compliance assessments for the Legal Metrology (Packaged Commodities) Rules, 2011.

**Core Principle:** *AI detects. Rules validate. Evidence explains. Officers decide.*

**Current State:** Physical package inspection is manual, error-prone, and resource-intensive.
**Target State:** Automated OCR, Rule-based validation, Visual evidence linking, and Officer verification.

---

## 2. High-Level Architecture

The system is divided into distinct, decoupled modules.

```
[INSPECTOR UI] (React/Flutter)
          │
          │ (Upload / Capture)
          ▼
[API GATEWAY]
          │
          ▼
[IMAGE PROCESSING ENGINE] (OpenCV)
          │
          ▼
[OCR & TEXT LOCALIZATION] (PaddleOCR)
          │
          ▼
[DECLARATION EXTRACTION] (VLM / LLM)
          │
          ▼
[COMPLIANCE RULES ENGINE] (JSON/YAML)
          │
          ▼
[EVIDENCE ENGINE]
          │
          ▼
[HUMAN-IN-THE-LOOP REVIEW]
          │
          ▼
[REPORT GENERATION & DB]
```

---

## 3. Technical Stack

| Component | Technology |
| :--- | :--- |
| **Frontend** | React / Next.js (Web), Flutter (Mobile) |
| **Backend** | Python, FastAPI |
| **Database** | PostgreSQL (Relational Data), MinIO/S3 (Object Storage) |
| **Computer Vision** | OpenCV, YOLO (for package detection) |
| **OCR Engine** | PaddleOCR (Multilingual support) |
| **LLM / VLM** | LLaVA or GPT-4o-mini (For structured extraction) |
| **Rules Engine** | Custom Python Class + JSON Schema |
| **Deployment** | Docker, Kubernetes (for scale) |

---

## 4. MVP Scope Definition

For the initial SIH submission, the MVP focuses on the **"Evidence-First"** workflow.

### 4.1 In Scope (Core Features)
1.  **Package Upload:** Accept multiple images (Front, Back, Side).
2.  **Image Quality Check:** Blur, glare, and resolution assessment.
3.  **OCR & Localization:** Detect text regions and confidence scores.
4.  **Structured Extraction:** Convert raw text into specific declaration fields.
5.  **Rules-as-Code Engine:** Apply legal rules to extracted data.
6.  **Evidence Linking:** Highlight the exact bounding box on the package image.
7.  **Human Review:** Officer confirmation/override workflow.
8.  **Report Generation:** PDF report with findings and evidence.

### 4.2 Out of Scope (Future Roadmap)
*   E-commerce scraping/integration.
*   Multilingual (beyond English/Hindi basic proof).
*   3D package reconstruction.
*   Product fingerprinting/change detection (MVP).
*   GIS analytics.

---

## 5. Database Schema

Key entities for the MVP:

```sql
-- Product Table
CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    brand VARCHAR(255),
    name VARCHAR(255),
    category VARCHAR(100), -- e.g., Pre-packaged Food
    barcode VARCHAR(100)
);

-- Inspection Table
CREATE TABLE inspections (
    inspection_id SERIAL PRIMARY KEY,
    product_id INT REFERENCES products(product_id),
    inspector_id INT,
    ruleset_version VARCHAR(20),
    model_version VARCHAR(20),
    status VARCHAR(50), -- COMPLIANT, REVIEW, VIOLATION
    created_at TIMESTAMP DEFAULT NOW()
);

-- Images Table
CREATE TABLE images (
    image_id SERIAL PRIMARY KEY,
    inspection_id INT REFERENCES inspections(inspection_id),
    filename VARCHAR(255),
    is_front BOOLEAN,
    is_back BOOLEAN,
    is_side BOOLEAN
);

-- OCR Detections Table (The Evidence)
CREATE TABLE ocr_detections (
    detection_id SERIAL PRIMARY KEY,
    image_id INT REFERENCES images(image_id),
    text TEXT,
    field_type VARCHAR(50), -- e.g., MRP, MANUFACTURER
    confidence FLOAT,
    bbox JSONB -- [x1, y1, x2, y2]
);

-- Findings / Rules Engine Output
CREATE TABLE findings (
    finding_id SERIAL PRIMARY KEY,
    inspection_id INT REFERENCES inspections(inspection_id),
    detection_id INT REFERENCES ocr_detections(detection_id),
    rule_id VARCHAR(50),
    status VARCHAR(50), -- PASS, FAIL, MANUAL_REVIEW
    reason TEXT
);
```

---

## 6. Detailed Module Implementation

### 6.1 Image Processing
*   **Preprocessing:** Grayscale conversion, contrast adjustment (CLAHE), rotation correction.
*   **Quality Check:** Measure blur (Laplacian variance) and glare detection (brightness threshold). Reject images with < 0.5 blur score or extreme glare.

### 6.2 OCR Pipeline
*   Use **PaddleOCR** to detect text lines.
*   **Key Output:** `{'text': '₹120', 'bbox': [x,y,w,h], 'confidence': 0.96}`.
*   **Confidence Threshold:** If confidence < 0.7, route to "Manual Review" automatically.

### 6.3 Semantic Extraction (The "Brain")
*   Use a Vision-Language Model (VLM) to interpret OCR output.
*   **Input:** Bounding box image + Context.
*   **Output:** Structured JSON (e.g., `{"mrp": "120", "unit": "INR", "confidence": 0.95}`).
*   **Constraint:** The LLM does *not* decide compliance; it only reports what is present.

### 6.4 Rules-as-Code Engine
This is the core compliance logic. Rules are defined in JSON/YAML files, not hardcoded.

---

## 7. MVP Ruleset: The 8-10 Key Declarations

This section defines the exact 10 rules to be implemented for the MVP demo.

### 7.1 Rule Definition Structure
Each rule requires:
*   `rule_id`: Unique identifier.
*   `field`: The declaration field being checked (e.g., MRP).
*   `required`: Boolean (Must it exist?).
*   `validation`: Logic to validate the value (e.g., format regex, range check).
*   `applicable_categories`: List of product categories this rule applies to.
*   `severity`: How important this check is.

### 7.2 The 10 MVP Rules

| Rule ID | Field | Required? | Validation Logic | Applicable To | Severity |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **LM-001** | **MRP** | Yes | Must contain '₹' or 'Rs.', digits only. | All Commodities | High |
| **LM-002** | **Net Quantity** | Yes | Must contain 'g', 'ml', 'kg', 'L'. | All Commodities | High |
| **LM-003** | **Net Quantity Value** | Yes | Must be a positive number > 0. | All Commodities | High |
| **LM-004** | **Manufacturer / Packer** | Yes | Must contain business name and address. | All Commodities | High |
| **LM-005** | **Consumer Care** | Yes | Must contain a phone number or website. | All Commodities | High |
| **LM-006** | **Date Marking** | Yes | Format: DD/MM/YYYY or MM/YY. | All Commodities | Medium |
| **LM-007** | **Common Name** | Yes | Name of the product visible. | All Commodities | Medium |
| **LM-008** | **Country of Origin** | Conditional | Required if applicable (e.g., Foreign goods). | Conditional | Low |
| **LM-009** | **Retail Sale Price** | Conditional | Required if displayed separately from MRP. | Conditional | Low |
| **LM-010** | **Declaration of Retail Sale** | Conditional | Required for some specific categories. | Conditional | Low |

### 7.3 Rule Evaluation Logic (Python Pseudocode)

```python
class RuleEngine:
    def __init__(self, rules_config):
        self.rules = rules_config

    def evaluate(self, inspection_data):
        findings = []
        extracted_fields = inspection_data['declarations']
        category = inspection_data['category']

        for rule in self.rules:
            # 1. Check Category Applicability
            if rule['applicable_categories'] != "All" and category not in rule['applicable_categories']:
                continue

            # 2. Check Presence
            detected = rule['field'] in extracted_fields
            confidence = extracted_fields[rule['field']]['confidence'] if detected else 0.0

            # 3. Validation
            status = "PASS"
            reason = ""

            if not rule['required'] and not detected:
                status = "N/A"
                reason = "Not required for this category"
            elif not detected:
                status = "VIOLATION"
                reason = f"{rule['field']} missing"
            else:
                # Run specific validation (Regex, etc.)
                if not self._validate_value(extracted_fields[rule['field']]['value'], rule['validation']):
                    status = "VIOLATION"
                    reason = f"{rule['field']} format incorrect"

            findings.append({
                "rule_id": rule['rule_id'],
                "field": rule['field'],
                "detected_value": extracted_fields[rule['field']]['value'] if detected else "Not Found",
                "confidence": confidence,
                "status": status,
                "reason": reason
            })

        return findings

    def _validate_value(self, value, validation_config):
        # Placeholder for regex or numerical logic
        return True
```

---

## 8. API Endpoints (RESTful)

*   `POST /api/v1/inspections` - Create new inspection.
*   `POST /api/v1/inspections/{id}/images` - Upload images.
*   `POST /api/v1/inspections/{id}/analyze` - Trigger AI pipeline.
*   `GET /api/v1/inspections/{id}/findings` - Get compliance results.
*   `POST /api/v1/findings/{id}/review` - Officer confirms/rejects finding.
*   `GET /api/v1/reports/{id}/pdf` - Generate report.

---

## 9. The "Evidence" Visualization

When a user clicks a "Violation" finding:
1.  **System Fetches:** The specific `detection_id`.
2.  **System Fetches:** The bounding box coordinates.
3.  **Frontend Renders:** The original image + a transparent overlay rectangle at those coordinates.
4.  **System Renders:** The extracted text and OCR confidence next to the box.

**Example UI Response:**
```json
{
  "finding_id": "f_1024",
  "rule": "LM-005 (Consumer Care)",
  "status": "VIOLATION",
  "evidence": {
    "image_url": "https://storage.s3/bucket/back_panel.jpg",
    "bounding_box": [150, 500, 300, 550],
    "detected_text": "No information",
    "confidence": 0.0
  },
  "recommended_action": "Request higher resolution image or check rear panel."
}
```

---

## 10. MVP Acceptance Criteria

The prototype is considered successful if it can demonstrate:

1.  **Input:** A real package photo is uploaded.
2.  **Process:** AI detects 8 out of 10 required fields with >80% average confidence.
3.  **Output:** A "Potential Non-Compliance" is flagged for missing "Consumer Care".
4.  **Evidence:** The user can click the flag and see the exact area on the photo where the AI failed.
5.  **Review:** The user can verify the finding or override it.
6.  **Record:** The inspection is saved to the database.

---

## 11. Future Roadmap

*   **Phase 2:** Multilingual OCR (Hindi, Regional languages).
*   **Phase 3:** Calibration tool for font-size measurement.
*   **Phase 4:** Integration with e-commerce listings (physical vs. online check).
*   **Phase 5:** Product Fingerprinting (detecting changes in packaging over time).
```
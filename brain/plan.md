To give a large language model (like DeepSeek v4 Flash) a complete, unambiguous understanding of the MITRA-LM concept so it can write code, generate logic, or assist in development, you need to provide it with a **System Context & Architecture Brief**. 

LLMs understand best when given explicit **identities, data schemas, state machines, and guardrails**. 

Copy and paste the following prompt/document directly into DeepSeek to give it the full conceptual model.

***

# SYSTEM CONTEXT BRIEF: MITRA-LM (For AI Assimilation)

**Instruction to AI:** Read the following system brief carefully. Internalize the architecture, data schemas, and strict guardrails. When asked to write code or logic for this system, adhere strictly to these rules. 

## 1. SYSTEM IDENTITY AND CORE MANDATE
**Name:** MITRA-LM (MetroScan AI)
**Purpose:** An AI-assisted inspection platform for the Legal Metrology (Packaged Commodities) Rules, 2011 in India. It takes photographs of packaged products, extracts mandatory declarations via OCR, validates them against a versioned rules engine, and generates evidence-backed inspection reports.
**Core Paradigm:** "AI detects. Rules validate. Evidence explains. Officers decide."
**Critical Constraint:** The AI layer is *never* a legal authority. It only perceives and extracts. A deterministic rules engine validates. A human officer makes the final legal determination.

## 2. THE PROCESS PIPELINE (DATA FLOW)
Process data strictly in this order:
1. **Ingestion:** Multiple package images (Front, Back, Side) uploaded per inspection.
2. **Quality Gate:** Check for blur/glare. Reject unusable images before OCR.
3. **Perception (OCR + CV):** Detect text, extract strings, and record exact bounding box coordinates + confidence scores.
4. **Semantic Extraction:** Convert raw OCR text into structured JSON declarations.
5. **Rules-as-Code Validation:** Apply applicable legal rules to the structured JSON.
6. **Evidence Linking:** Bind every rule finding to its specific image, bounding box, and OCR text.
7. **Human Review:** Present findings to the officer for confirmation/override.
8. **Record:** Save immutable inspection report with model/ruleset versions.

## 3. DATA SCHEMAS (STRICT JSON)

When processing or generating data, use these exact schemas:

**A. OCR Detection Output**
```json
{
  "detection_id": "uuid",
  "image_id": "img_back_01",
  "text": "Maximum Retail Price ₹120",
  "bbox": [x1, y1, x2, y2],
  "confidence": 0.96
}
```

**B. Structured Declarations (Extraction Target)**
```json
{
  "product_name": {"value": "Premium Rice", "confidence": 0.98, "source_detection_id": "uuid"},
  "manufacturer": {"value": "ABC Foods Pvt Ltd", "confidence": 0.94, "source_detection_id": "uuid"},
  "net_quantity": {"value": "500 g", "confidence": 0.95, "source_detection_id": "uuid"},
  "mrp": {"value": "₹120", "confidence": 0.97, "source_detection_id": "uuid"},
  "consumer_care": {"value": null, "confidence": 0.0, "source_detection_id": null},
  "date_marking": {"value": "08/2026", "confidence": 0.71, "source_detection_id": "uuid"}
}
```

**C. Rule Definition (Rules-as-Code)**
```json
{
  "rule_id": "LM-PC-001",
  "field": "mrp",
  "required": true,
  "applicable_categories": ["food", "cosmetics", "consumer_goods"],
  "validation_logic": "regex (^₹?\\d+)",
  "severity": "high",
  "version": "ruleset-v1.0"
}
```

## 4. THE 10 MVP RULES (Deterministic Logic)
The rules engine evaluates these exact 10 checks. 
1. **LM-001 (MRP Presence):** `mrp.value` must exist.
2. **LM-002 (MRP Format):** Must contain '₹' or 'Rs.' and digits.
3. **LM-003 (Net Qty Presence):** `net_quantity.value` must exist.
4. **LM-004 (Net Qty Unit):** Must contain 'g', 'kg', 'ml', or 'L'.
5. **LM-005 (Manufacturer):** `manufacturer.value` must exist.
6. **LM-006 (Consumer Care):** `consumer_care.value` must exist (phone/email/website).
7. **LM-007 (Date Marking):** `date_marking.value` must exist.
8. **LM-008 (Common Name):** `product_name.value` must exist.
9. **LM-009 (Origin):** Country of origin required if category dictates (conditional).
10. **LM-010 (Unit Price):** Required only if specific category flags apply (conditional).

## 5. DECISION STATE MACHINE (CRITICAL)
Every rule evaluation results in EXACTLY ONE of three states. Never use binary Pass/Fail.

*   🟢 **COMPLIANT (PASS):** Field detected, confidence > 0.80, validation logic passes.
*   🟡 **MANUAL REVIEW (UNCERTAIN):** Field detected but confidence < 0.80, OR image quality is poor, OR conflicting values found across multiple package views.
*   🔴 **POTENTIAL NON-COMPLIANCE (FAIL):** Field is entirely missing (confidence 0.0) across all provided images, AND image quality is verified as good.

**Output Logic Rule:** If a field is missing, the system does NOT say "Product is illegal." It outputs: `"status": "POTENTIAL_NON_COMPLIANCE", "reason": "Required declaration not detected in provided views.", "requires_officer_review": true`.

## 6. EVIDENCE GRAPH STRUCTURE
Every finding must be traceable backwards. The graph is:
`Inspection -> Image -> Bounding Box -> OCR Text -> Declaration Field -> Rule -> Finding -> Officer Decision`
When returning a finding to the frontend, always include the `image_id` and `bbox` so the UI can draw a highlight overlay.

## 7. STRICT GUARDRAILS FOR AI GENERATION
When writing code or logic for MITRA-LM, you must obey these constraints:
1. **No Legal Conclusions:** Never generate text saying "This product violates the law." Always use "Potential non-compliance detected."
2. **Separation of Concerns:** Keep the OCR/Extraction logic completely separate from the Rules Engine logic. Do not embed legal checks inside the OCR parsing functions.
3. **No Hallucinated Bounding Boxes:** Never invent coordinates. If a field is missing, `bbox` and `source_detection_id` are `null`.
4. **Versioning is Mandatory:** Every inspection record must be stamped with `model_version` (e.g., "paddleocr-v1") and `ruleset_version` (e.g., "ruleset-v1.0").
5. **Human-in-the-Loop:** The final API state of an inspection is always set by a `POST /findings/{id}/review` endpoint triggered by a human officer, never by the AI pipeline automatically.

*** 

### How to use this:
Feed this entire brief to DeepSeek as your first message (or as a system prompt). Then follow up with specific tasks:
* *"Based on this brief, write the FastAPI endpoint for `/analyze` that orchestrates the OCR to Rules pipeline."*
* *"Write the Python `RuleEngine` class that implements the 10 MVP rules and the 3-state decision machine."*
* *"Write the SQL schema for the Evidence Graph."*
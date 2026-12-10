# MITRA-LM (MetroScan AI)

**AI-assisted inspection platform for the Legal Metrology (Packaged Commodities) Rules, 2011 (India).**

Photograph a packaged product → extract the mandatory declarations with OCR → validate them against a versioned, deterministic rules engine → generate an evidence-backed inspection report for human sign-off.

> **AI detects. Rules validate. Evidence explains. Officers decide.**
> The AI layer never makes a legal determination — it perceives and extracts. A deterministic rules engine validates. A human officer issues the final decision.

---

## Table of contents

- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Repo layout](#repo-layout)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [API reference](#api-reference)
- [Data model](#data-model)
- [The 10 rules](#the-10-rules)
- [Decision states](#decision-states)
- [Evidence graph](#evidence-graph)
- [Frontend](#frontend)
- [OCR modes](#ocr-modes)
- [Limitations & roadmap](#limitations--roadmap)

---

## How it works

```
 Ingestion        Quality Gate      Perception        Extraction
┌──────────┐   ┌──────────────┐   ┌──────────────┐   ┌────────────────┐
│ Front /  │──▶│ blur & glare │──▶│ OCR + bbox + │──▶│ structured     │
│ Back /   │   │ reject unusable│  │ confidence   │   │ declarations   │
│ Side jpg │   └──────────────┘   └──────────────┘   └───────┬────────┘
└──────────┘                                                 │
                                                             ▼
  Human review   ◀── Evidence        Rules-as-code    ◀─────────────
┌──────────────┐   ┌──────────────┐   ┌──────────────────────┐
│ officer      │◀──│ link finding │◀──│ 10 deterministic     │
│ confirms /   │   │ to image,    │   │ regex/presence checks│
│ overrides    │   │ bbox, text   │   └──────────────────────┘
└──────┬───────┘   └──────────────┘
       ▼
  Immutable report, stamped with model_version + ruleset_version
```

Design guardrails baked into the code:

- **No legal conclusions** — output is always *"Potential non-compliance detected"*, never *"this product violates the law"*.
- **Separation of concerns** — OCR/extraction code never contains legal checks; the rules engine never touches pixels.
- **No hallucinated bounding boxes** — a missing field has `bbox = null` and `source_detection_id = null`.
- **Versioning is mandatory** — every inspection records `model_version` and `ruleset_version`.
- **Human-in-the-loop** — the final status only changes through `POST /findings/{id}/review`, called by an officer, never by the pipeline.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.11, **FastAPI**, SQLAlchemy 2 (async), Alembic (scaffolded, no migrations yet) |
| Database | SQLite (`aiosqlite`) locally · **PostgreSQL 16** in Docker |
| OCR | **PaddleOCR** when installed → falls back to a deterministic **mock OCR** (see [OCR modes](#ocr-modes)) |
| Vision | OpenCV headless (blur/glare quality gate), Pillow, NumPy |
| Frontend | **Astro 7** + vanilla TS, Node adapter (standalone) |
| Packaging | Docker Compose (`db` + `backend` + `frontend`) |

## Repo layout

```
.
├── backend/
│   ├── app/
│   │   ├── api/routes.py          # all REST endpoints
│   │   ├── core/                  # config (pydantic-settings), async DB session
│   │   ├── models/models.py       # Product, Inspection, Image, OcrDetection, Finding
│   │   ├── schemas/schemas.py     # Pydantic request/response models
│   │   ├── services/
│   │   │   ├── image_processor.py # quality gate (blur / glare)
│   │   │   ├── ocr_engine.py      # PaddleOCR or mock OCR
│   │   │   ├── extractor.py       # raw OCR text → structured declarations
│   │   │   ├── rules_engine.py    # the 10 rules + 3-state decision machine
│   │   │   └── analyzer.py        # pipeline orchestrator
│   │   └── main.py                # FastAPI app, CORS, static /uploads
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   └── src/pages/                 # dashboard, inspections, findings
├── brain/                         # system context brief + implementation plan
├── docker-compose.yml
└── DESIGN.md                      # Geist / Vercel design-language reference
```

## Quick start

### Option A — local (no Docker, recommended for dev)

Backend uses SQLite out of the box, so Postgres is optional.

```bash
# 1. backend — http://localhost:8000
cd backend
python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 2. frontend — http://localhost:3000 (in a second terminal)
cd frontend
npm install
npm run dev -- --background     # astro dev status | logs | stop
```

Open **http://localhost:3000**. Tables are created automatically on backend startup.

### Option B — full Docker stack (Postgres + both apps)

```bash
docker compose up --build
```

| Service | Port |
|---|---|
| frontend (Astro) | 3000 |
| backend (FastAPI) | 8000 |
| Postgres 16 | 5432 |

Interactive API docs: **http://localhost:8000/docs** · health check: **http://localhost:8000/health**

## Configuration

`backend/.env` (all values optional — defaults in `app/core/config.py` keep a fresh clone runnable):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./mitra_lm.db` | async DB URL |
| `SYNC_DATABASE_URL` | `sqlite:///./mitra_lm.db` | sync DB URL (alembic/scripts) |
| `UPLOAD_DIR` | `uploads` | where uploaded package photos land |
| `MAX_FILE_SIZE` | `10485760` (10 MB) | per-image upload cap → HTTP 413 |
| `CORS_ORIGINS` | `localhost:3000`, `localhost:5173` | allowed browser origins |
| `OCR_CONFIDENCE_THRESHOLD` | `0.7` | detection confidence cut-off |
| `RULESET_VERSION` / `MODEL_VERSION` | `ruleset-v1.0` / `paddleocr-v1` | stamped on every inspection |

Frontend dev server proxies `/api` and `/uploads` to `http://localhost:8000` (see `frontend/astro.config.mjs`); the pages themselves call `http://localhost:8000/api/v1` directly.

## API reference

Base path: `/api/v1`

### Products
| Method | Path | Purpose |
|---|---|---|
| `POST` | `/products` | create product (`brand`, `name`, `category`, `barcode`) |
| `GET` | `/products/{product_id}` | fetch product |

### Inspections
| Method | Path | Purpose |
|---|---|---|
| `POST` | `/inspections` | create inspection → `status: PENDING` |
| `GET` | `/inspections` | list (newest first, `skip`/`limit`) |
| `GET` | `/inspections/{id}` | single inspection |

### Images
| Method | Path | Purpose |
|---|---|---|
| `POST` | `/inspections/{id}/images` | multipart upload, `is_front` / `is_back` / `is_side` flags, ≤ 10 MB |
| `GET` | `/inspections/{id}/images` | list uploaded images |

### Analysis
| Method | Path | Purpose |
|---|---|---|
| `POST` | `/inspections/{id}/analyze` | run the full pipeline: quality gate → OCR → extraction → rules → findings |
| `GET` | `/inspections/{id}/findings` | all findings for an inspection |

### Findings, evidence & review
| Method | Path | Purpose |
|---|---|---|
| `GET` | `/findings/{finding_id}` | single finding |
| `GET` | `/findings/{finding_id}/evidence` | evidence bundle: rule, value, confidence, OCR text, `bbox`, source image |
| `POST` | `/findings/{finding_id}/review` | **officer decision** — `{officer_status, officer_notes}` |

Example end-to-end flow:

```bash
# create inspection
curl -X POST localhost:8000/api/v1/inspections -H 'Content-Type: application/json' \
     -d '{"product_id": 1, "inspector_id": 1}'

# upload a package photo
curl -X POST 'localhost:8000/api/v1/inspections/1/images?is_back=true' \
     -F file=@back.jpg

# run the pipeline
curl -X POST localhost:8000/api/v1/inspections/1/analyze

# inspect evidence, then record the officer's decision
curl localhost:8000/api/v1/findings/1/evidence
curl -X POST localhost:8000/api/v1/findings/1/review \
     -H 'Content-Type: application/json' \
     -d '{"officer_status": "CONFIRMED", "officer_notes": "MRP not printed on back panel"}'
```

## Data model

| Table | Key columns |
|---|---|
| `products` | `brand`, `name`, `category`, `barcode` |
| `inspections` | `product_id`, `inspector_id`, `status`, **`ruleset_version`**, **`model_version`**, timestamps |
| `images` | `inspection_id`, `filename`, `filepath`, `is_front/is_back/is_side`, `quality_score` |
| `ocr_detections` | `image_id`, `text`, `confidence`, **`bbox [x1,y1,x2,y2]`** (JSON) |
| `findings` | `inspection_id`, `detection_id?`, `rule_id`, `field`, `detected_value`, `status`, `reason`, `confidence`, `officer_status`, `officer_notes` |

## The 10 rules

Deterministic checks in `backend/app/services/rules_engine.py`. Applicability is per product category (`food`, `cosmetics`, `consumer_goods`, `electronics`, `imported`).

| ID | Field | Check | Severity |
|---|---|---|---|
| `LM-001` | `mrp` | MRP present, `₹`/`Rs.` + digits | high |
| `LM-002` | `mrp` | MRP contains a numeric value | high |
| `LM-003` | `net_quantity` | unit is `g`, `kg`, `ml` or `L` | high |
| `LM-004` | `net_quantity` | quantity is a positive number | high |
| `LM-005` | `manufacturer` | manufacturer/packer name & address present | high |
| `LM-006` | `consumer_care` | phone, email or website present | high |
| `LM-007` | `date_marking` | `DD/MM/YYYY` / `MM/YY` / Mfg / Best-before present | medium |
| `LM-008` | `product_name` | common name visible | medium |
| `LM-009` | `country_of_origin` | required for imported/electronic goods *(conditional)* | low |
| `LM-010` | `unit_price` | required only where the category flags it *(conditional)* | low |

## Decision states

Every rule evaluation returns exactly **one** of four states — never a bare pass/fail:

| State | Meaning |
|---|---|
| 🟢 `COMPLIANT` | field detected, confidence > 0.80, validation passes |
| 🟡 `MANUAL_REVIEW` | field found but confidence < 0.80, image quality poor, or views disagree |
| ⚪ `N/A` | rule not applicable to this product category |
| 🔴 `POTENTIAL_NON_COMPLIANCE` | required field missing across all views **and** image quality verified good |

A missing field never becomes a verdict: the finding is stored as
`"status": "POTENTIAL_NON_COMPLIANCE"` with
`"reason": "Required declaration not detected in provided views."`, the inspection
rolls up to the same overall status (`COMPLIANT` → `MANUAL_REVIEW` →
`POTENTIAL_NON_COMPLIANCE`, worst finding wins), and the case still ends at the
officer's `POST /findings/{id}/review`.

## Evidence graph

Every finding traces backwards through the whole chain:

```
Inspection → Image → BBox → OCR Text → Declaration Field → Rule → Finding → Officer Decision
```

`GET /findings/{id}/evidence` returns the `image_id`, `filepath` and `bbox` so the UI can draw a highlight overlay on the exact region the finding came from. Nothing is asserted without a source: if the field was never detected, `image` and `detection` come back `null`.

## Frontend

Astro 7, server-rendered via the Node adapter, Vercel-Geist-style black-on-near-white UI (`DESIGN.md`).

| Route | Screen |
|---|---|
| `/` | dashboard — hero, 10-rule explainer, recent inspections |
| `/inspections` | list + **New Inspection** (create, upload front/back/side photos) |
| `/inspections/[id]` | inspection detail, uploaded images, **Run Analysis** button |
| `/inspections/[id]/findings` | findings & evidence viewer with officer review controls |

```bash
cd frontend && npm install && npm run dev -- --background
astro dev status | astro dev logs | astro dev stop
```

## OCR modes

`backend/app/services/ocr_engine.py` picks its engine at import time:

- **PaddleOCR installed** → real detections with bounding boxes and confidences.
- **Not installed** (e.g. Python 3.14, where paddle wheels are unavailable) → a deterministic **mock OCR** returns a fixed set of rice-label detections (`Premium Basmati Rice`, `Maximum Retail Price Rs. 245`, …) whatever image you upload, so the pipeline, rules engine and UI stay fully exercisable end to end. `paddlepaddle` / `paddleocr` are commented out in `requirements.txt`.

To enable real OCR on Python 3.11:

```bash
pip install paddlepaddle==2.6.1 paddleocr==2.8.1
```

## Limitations & roadmap

- Mock OCR returns canned text — swap in PaddleOCR (or Tesseract/EasyOCR) before trusting any extraction result.
- Quality gate is fixed heuristics (Laplacian variance < 100 = blurry, mean brightness > 220 = glare, < 500×500 = low res); `is_usable` is `score >= 0.5`. Thresholds are not per-device calibrated.
- Rules are hard-coded Python dicts — a `rules.json` loader is scaffolded (`RULES_CONFIG_PATH`) but not wired up.
- No auth yet: `inspector_id` is passed in the request body, and any client can call `/review`.
- Reports are API-only; PDF export (`reportlab` is already a dependency) is not exposed yet.

---

*Rules reference: Legal Metrology (Packaged Commodities) Rules, 2011, Government of India. MITRA-LM is an inspection aid — it flags potential non-compliance for human review and does not issue legal determinations.*

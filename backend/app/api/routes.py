import os
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.config import get_settings
from app.models.models import Product, Inspection, Image, Finding, OcrDetection
from app.schemas.schemas import (
    ProductCreate, ProductResponse,
    InspectionCreate, InspectionResponse,
    ImageResponse, FindingResponse, FindingReview,
    AnalysisResult
)
from app.services.analyzer import analyze_inspection

router = APIRouter()
settings = get_settings()

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


# ──── Product Endpoints ────
@router.post("/products", response_model=ProductResponse)
async def create_product(product: ProductCreate, db: AsyncSession = Depends(get_db)):
    db_product = Product(**product.model_dump())
    db.add(db_product)
    await db.commit()
    await db.refresh(db_product)
    return db_product


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.product_id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


# ──── Inspection Endpoints ────
@router.post("/inspections", response_model=InspectionResponse)
async def create_inspection(inspection: InspectionCreate, db: AsyncSession = Depends(get_db)):
    db_inspection = Inspection(
        product_id=inspection.product_id,
        inspector_id=inspection.inspector_id,
        ruleset_version=settings.RULESET_VERSION,
        model_version=settings.MODEL_VERSION,
        status="PENDING"
    )
    db.add(db_inspection)
    await db.commit()
    await db.refresh(db_inspection)
    return db_inspection


@router.get("/inspections/{inspection_id}", response_model=InspectionResponse)
async def get_inspection(inspection_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Inspection).where(Inspection.inspection_id == inspection_id))
    inspection = result.scalar_one_or_none()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return inspection


@router.get("/inspections", response_model=list[InspectionResponse])
async def list_inspections(skip: int = 0, limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Inspection).order_by(Inspection.created_at.desc()).offset(skip).limit(limit))
    return result.scalars().all()


# ──── Image Upload Endpoints ────
@router.post("/inspections/{inspection_id}/images", response_model=ImageResponse)
async def upload_image(
    inspection_id: int,
    file: UploadFile = File(...),
    is_front: bool = False,
    is_back: bool = False,
    is_side: bool = False,
    db: AsyncSession = Depends(get_db)
):
    # Verify inspection exists
    result = await db.execute(select(Inspection).where(Inspection.inspection_id == inspection_id))
    inspection = result.scalar_one_or_none()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")

    # Save file
    ext = Path(file.filename).suffix or ".jpg"
    filename = f"{inspection_id}_{uuid.uuid4().hex[:8]}{ext}"
    filepath = os.path.join(settings.UPLOAD_DIR, filename)

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large")

    with open(filepath, "wb") as f:
        f.write(content)

    db_image = Image(
        inspection_id=inspection_id,
        filename=filename,
        filepath=filepath,
        is_front=is_front,
        is_back=is_back,
        is_side=is_side
    )
    db.add(db_image)
    await db.commit()
    await db.refresh(db_image)
    return db_image


@router.get("/inspections/{inspection_id}/images", response_model=list[ImageResponse])
async def list_images(inspection_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Image).where(Image.inspection_id == inspection_id))
    return result.scalars().all()


# ──── Analysis Endpoint ────
@router.post("/inspections/{inspection_id}/analyze")
async def analyze(inspection_id: int, db: AsyncSession = Depends(get_db)):
    try:
        result = await analyze_inspection(inspection_id, db)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# ──── Findings Endpoints ────
@router.get("/inspections/{inspection_id}/findings", response_model=list[FindingResponse])
async def get_findings(inspection_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Finding).where(Finding.inspection_id == inspection_id).order_by(Finding.finding_id)
    )
    return result.scalars().all()


@router.get("/findings/{finding_id}", response_model=FindingResponse)
async def get_finding(finding_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Finding).where(Finding.finding_id == finding_id))
    finding = result.scalar_one_or_none()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    return finding


@router.post("/findings/{finding_id}/review", response_model=FindingResponse)
async def review_finding(finding_id: int, review: FindingReview, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Finding).where(Finding.finding_id == finding_id))
    finding = result.scalar_one_or_none()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    finding.officer_status = review.officer_status
    finding.officer_notes = review.officer_notes
    await db.commit()
    await db.refresh(finding)
    return finding


# ──── Evidence / Detection Endpoints ────
@router.get("/findings/{finding_id}/evidence")
async def get_evidence(finding_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Finding).where(Finding.finding_id == finding_id))
    finding = result.scalar_one_or_none()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    evidence = {
        "finding_id": finding.finding_id,
        "rule_id": finding.rule_id,
        "field": finding.field,
        "status": finding.status,
        "detected_value": finding.detected_value,
        "confidence": finding.confidence,
        "reason": finding.reason,
        "image": None,
        "detection": None
    }

    if finding.detection_id:
        det_result = await db.execute(select(OcrDetection).where(OcrDetection.detection_id == finding.detection_id))
        detection = det_result.scalar_one_or_none()
        if detection:
            evidence["detection"] = {
                "text": detection.text,
                "bbox": detection.bbox,
                "confidence": detection.confidence
            }
            img_result = await db.execute(select(Image).where(Image.image_id == detection.image_id))
            image = img_result.scalar_one_or_none()
            if image:
                evidence["image"] = {
                    "image_id": image.image_id,
                    "filename": image.filename,
                    "filepath": image.filepath
                }

    return evidence

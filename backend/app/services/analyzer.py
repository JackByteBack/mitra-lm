import os
import uuid
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.models import Inspection, Image, OcrDetection, Finding, Product
from app.services.image_processor import ImageProcessor
from app.services.ocr_engine import OcrEngine
from app.services.extractor import SemanticExtractor
from app.services.rules_engine import RuleEngine, get_decision_state
from app.core.config import get_settings

settings = get_settings()
image_processor = ImageProcessor()
ocr_engine = OcrEngine()
extractor = SemanticExtractor()
rule_engine = RuleEngine()


async def analyze_inspection(inspection_id: int, db: AsyncSession) -> dict:
    # Fetch inspection
    result = await db.execute(select(Inspection).where(Inspection.inspection_id == inspection_id))
    inspection = result.scalar_one_or_none()
    if not inspection:
        raise ValueError(f"Inspection {inspection_id} not found")

    # Fetch images
    img_result = await db.execute(select(Image).where(Image.inspection_id == inspection_id))
    images = img_result.scalars().all()

    if not images:
        raise ValueError("No images found for this inspection")

    # Process each image through the pipeline
    all_detections = []
    for image in images:
        # Step 1: Quality check
        quality = image_processor.check_quality(image.filepath)
        image.quality_score = quality["quality_score"]

        if not quality["is_usable"]:
            continue

        # Step 2: OCR extraction
        detections = ocr_engine.extract_text(image.filepath)

        # Step 3: Store detections and collect them
        for det in detections:
            db_detection = OcrDetection(
                image_id=image.image_id,
                text=det["text"],
                confidence=det["confidence"],
                bbox=det["bbox"]
            )
            db.add(db_detection)
            all_detections.append(det)

    await db.flush()

    # Step 4: Semantic extraction
    declarations = extractor.extract(all_detections)

    # Step 5: Rules validation
    category = "food"
    if inspection.product_id:
        prod_result = await db.execute(select(Product).where(Product.product_id == inspection.product_id))
        product = prod_result.scalar_one_or_none()
        if product:
            category = product.category

    raw_findings = rule_engine.evaluate(declarations, category)

    # Step 6: Store findings and determine overall status
    overall_status = "COMPLIANT"
    finding_count = {"compliant": 0, "manual_review": 0, "non_compliant": 0}

    for f in raw_findings:
        finding = Finding(
            inspection_id=inspection_id,
            rule_id=f["rule_id"],
            field=f["field"],
            detected_value=f["detected_value"],
            status=f["status"],
            reason=f["reason"],
            confidence=f["confidence"]
        )
        db.add(finding)

        if f["status"] == "POTENTIAL_NON_COMPLIANCE":
            finding_count["non_compliant"] += 1
            if overall_status != "POTENTIAL_NON_COMPLIANCE":
                overall_status = "POTENTIAL_NON_COMPLIANCE"
        elif f["status"] == "MANUAL_REVIEW":
            finding_count["manual_review"] += 1
            if overall_status == "COMPLIANT":
                overall_status = "MANUAL_REVIEW"
        else:
            finding_count["compliant"] += 1

    # Update inspection status
    inspection.status = overall_status
    inspection.model_version = settings.MODEL_VERSION
    inspection.ruleset_version = settings.RULESET_VERSION

    await db.commit()

    return {
        "inspection_id": inspection_id,
        "total_rules_checked": len(raw_findings),
        "compliant": finding_count["compliant"],
        "manual_review": finding_count["manual_review"],
        "non_compliant": finding_count["non_compliant"],
        "overall_status": overall_status,
        "findings": raw_findings,
        "declarations": declarations
    }

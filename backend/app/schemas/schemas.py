from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ProductBase(BaseModel):
    brand: Optional[str] = None
    name: Optional[str] = None
    category: str = "food"
    barcode: Optional[str] = None


class ProductCreate(ProductBase):
    pass


class ProductResponse(ProductBase):
    product_id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class InspectionCreate(BaseModel):
    product_id: Optional[int] = None
    inspector_id: Optional[int] = None


class InspectionResponse(BaseModel):
    inspection_id: int
    product_id: Optional[int]
    inspector_id: Optional[int]
    ruleset_version: Optional[str]
    model_version: Optional[str]
    status: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True
        protected_namespaces = ()


class ImageResponse(BaseModel):
    image_id: int
    filename: str
    is_front: bool
    is_back: bool
    is_side: bool
    quality_score: Optional[float]

    class Config:
        from_attributes = True


class OcrDetectionResponse(BaseModel):
    detection_id: int
    image_id: int
    text: str
    field_type: Optional[str]
    confidence: float
    bbox: Optional[list]

    class Config:
        from_attributes = True


class FindingResponse(BaseModel):
    finding_id: int
    inspection_id: int
    detection_id: Optional[int]
    rule_id: str
    field: str
    detected_value: Optional[str]
    status: str
    reason: Optional[str]
    confidence: Optional[float]
    officer_status: Optional[str]
    officer_notes: Optional[str]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class FindingReview(BaseModel):
    officer_status: str
    officer_notes: Optional[str] = None


class AnalysisResult(BaseModel):
    inspection_id: int
    total_rules_checked: int
    compliant: int
    manual_review: int
    non_compliant: int
    findings: list[FindingResponse]


class DeclaredExtraction(BaseModel):
    product_name: Optional[dict] = None
    manufacturer: Optional[dict] = None
    net_quantity: Optional[dict] = None
    mrp: Optional[dict] = None
    consumer_care: Optional[dict] = None
    date_marking: Optional[dict] = None
    country_of_origin: Optional[dict] = None
    unit_price: Optional[dict] = None

from sqlalchemy import Column, Integer, String, Float, Boolean, JSON, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Product(Base):
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, autoincrement=True)
    brand = Column(String(255))
    name = Column(String(255))
    category = Column(String(100))
    barcode = Column(String(100))
    created_at = Column(DateTime, server_default=func.now())

    inspections = relationship("Inspection", back_populates="product")


class Inspection(Base):
    __tablename__ = "inspections"

    inspection_id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.product_id"))
    inspector_id = Column(Integer)
    ruleset_version = Column(String(20))
    model_version = Column(String(20))
    status = Column(String(50), default="PENDING")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    product = relationship("Product", back_populates="inspections")
    images = relationship("Image", back_populates="inspection")
    findings = relationship("Finding", back_populates="inspection")


class Image(Base):
    __tablename__ = "images"

    image_id = Column(Integer, primary_key=True, autoincrement=True)
    inspection_id = Column(Integer, ForeignKey("inspections.inspection_id"))
    filename = Column(String(255))
    filepath = Column(String(500))
    is_front = Column(Boolean, default=False)
    is_back = Column(Boolean, default=False)
    is_side = Column(Boolean, default=False)
    quality_score = Column(Float)
    upload_time = Column(DateTime, server_default=func.now())

    inspection = relationship("Inspection", back_populates="images")
    detections = relationship("OcrDetection", back_populates="image")


class OcrDetection(Base):
    __tablename__ = "ocr_detections"

    detection_id = Column(Integer, primary_key=True, autoincrement=True)
    image_id = Column(Integer, ForeignKey("images.image_id"))
    text = Column(Text)
    field_type = Column(String(50))
    confidence = Column(Float)
    bbox = Column(JSON)  # [x1, y1, x2, y2]
    created_at = Column(DateTime, server_default=func.now())

    image = relationship("Image", back_populates="detections")


class Finding(Base):
    __tablename__ = "findings"

    finding_id = Column(Integer, primary_key=True, autoincrement=True)
    inspection_id = Column(Integer, ForeignKey("inspections.inspection_id"))
    detection_id = Column(Integer, ForeignKey("ocr_detections.detection_id"), nullable=True)
    rule_id = Column(String(50))
    field = Column(String(50))
    detected_value = Column(Text)
    status = Column(String(50))
    reason = Column(Text)
    confidence = Column(Float)
    officer_status = Column(String(50), nullable=True)
    officer_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    inspection = relationship("Inspection", back_populates="findings")
    detection = relationship("OcrDetection")

from typing import Optional
from app.core.config import get_settings

settings = get_settings()

try:
    from paddleocr import PaddleOCR
    PADDLE_AVAILABLE = True
except ImportError:
    PADDLE_AVAILABLE = False


class OcrEngine:
    def __init__(self):
        self.ocr = None
        if PADDLE_AVAILABLE:
            self.ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)

    def extract_text(self, image_path: str) -> list[dict]:
        if not self.ocr:
            return self._mock_ocr(image_path)

        result = self.ocr.ocr(image_path, cls=True)
        detections = []

        if result and result[0]:
            for line in result[0]:
                bbox_raw = line[0]
                text = line[1][0]
                confidence = float(line[1][1])

                # Convert [[x1,y1],[x2,y2],[x3,y3],[x4,y4]] to [x1,y1,x2,y2]
                x_coords = [p[0] for p in bbox_raw]
                y_coords = [p[1] for p in bbox_raw]
                bbox = [min(x_coords), min(y_coords), max(x_coords), max(y_coords)]

                detections.append({
                    "text": text.strip(),
                    "bbox": bbox,
                    "confidence": round(confidence, 3)
                })

        return detections

    def _mock_ocr(self, image_path: str) -> list[dict]:
        return [
            {"text": "Premium Basmati Rice", "bbox": [50, 30, 350, 70], "confidence": 0.97},
            {"text": "Net Quantity: 1 kg", "bbox": [50, 100, 280, 130], "confidence": 0.95},
            {"text": "Maximum Retail Price Rs. 245", "bbox": [50, 150, 400, 180], "confidence": 0.96},
            {"text": "Manufactured by: ABC Foods Pvt Ltd", "bbox": [50, 200, 450, 230], "confidence": 0.94},
            {"text": "Mfg: 08/2026", "bbox": [50, 250, 200, 280], "confidence": 0.93},
            {"text": "Consumer Care: 1800-123-4567", "bbox": [50, 300, 380, 330], "confidence": 0.92},
            {"text": "Country of Origin: India", "bbox": [50, 350, 320, 380], "confidence": 0.91},
            {"text": "www.abcfoods.com", "bbox": [50, 400, 250, 430], "confidence": 0.90},
        ]

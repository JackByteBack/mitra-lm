import cv2
import numpy as np
from pathlib import Path
from typing import Optional
from app.core.config import get_settings

settings = get_settings()


class ImageProcessor:
    def __init__(self):
        self.blur_threshold = settings.BLUR_THRESHOLD

    def check_quality(self, image_path: str) -> dict:
        img = cv2.imread(image_path)
        if img is None:
            return {"quality_score": 0.0, "is_usable": False, "issues": ["Could not read image"]}

        issues = []
        score = 1.0

        # Blur detection using Laplacian variance
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
        if blur_score < 100:
            issues.append("Image is blurry")
            score -= 0.4

        # Glare detection
        brightness = np.mean(gray)
        if brightness > 220:
            issues.append("Image has excessive glare/brightness")
            score -= 0.3
        elif brightness < 30:
            issues.append("Image is too dark")
            score -= 0.3

        # Resolution check
        height, width = img.shape[:2]
        if width < 500 or height < 500:
            issues.append(f"Low resolution: {width}x{height}")
            score -= 0.2

        # Check if image is rotated (aspect ratio)
        aspect = max(width, height) / min(width, height)
        if aspect > 3:
            issues.append("Image may be rotated or skewed")
            score -= 0.1

        score = max(0.0, score)
        return {
            "quality_score": round(score, 2),
            "is_usable": score >= 0.5,
            "issues": issues
        }

    def preprocess(self, image_path: str) -> np.ndarray:
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image: {image_path}")

        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # CLAHE contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Denoise
        denoised = cv2.fastNlMeansDenoising(enhanced, h=10)

        return denoised

    def get_image_info(self, image_path: str) -> dict:
        img = cv2.imread(image_path)
        if img is None:
            return {"exists": False}

        height, width = img.shape[:2]
        return {
            "exists": True,
            "width": width,
            "height": height,
            "channels": img.shape[2] if len(img.shape) > 2 else 1
        }

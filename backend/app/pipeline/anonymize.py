import io
from dataclasses import dataclass
from typing import Protocol

from PIL import Image, ImageFilter


@dataclass(frozen=True)
class Box:
    x1: int
    y1: int
    x2: int
    y2: int


class Detector(Protocol):
    def detect(self, image: Image.Image) -> list[Box]: ...


class Anonymizer(Protocol):
    def anonymize(self, image_bytes: bytes) -> bytes: ...


class NoOpAnonymizer:
    """Dev/test only. Production MUST use BlurAnonymizer with a real detector (GDPR)."""

    def anonymize(self, image_bytes: bytes) -> bytes:
        return image_bytes


class BlurAnonymizer:
    def __init__(self, detector: Detector, *, blur_radius: int = 15) -> None:
        self._detector = detector
        self._blur_radius = blur_radius

    def anonymize(self, image_bytes: bytes) -> bytes:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        for box in self._detector.detect(image):
            region = image.crop((box.x1, box.y1, box.x2, box.y2))
            region = region.filter(ImageFilter.GaussianBlur(self._blur_radius))
            image.paste(region, (box.x1, box.y1))
        out = io.BytesIO()
        image.save(out, format="JPEG", quality=90)
        return out.getvalue()

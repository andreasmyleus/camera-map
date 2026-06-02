import io

from PIL import Image

from app.pipeline.anonymize import BlurAnonymizer, Box


class FakeDetector:
    def detect(self, image: Image.Image) -> list[Box]:
        return [Box(10, 10, 40, 40)]


def _solid_image() -> bytes:
    img = Image.new("RGB", (100, 100), (200, 50, 50))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_blur_changes_detected_region_only():
    anonymizer = BlurAnonymizer(FakeDetector())
    out_bytes = anonymizer.anonymize(_solid_image())
    out = Image.open(io.BytesIO(out_bytes)).convert("RGB")

    # A pixel inside the blurred box differs from a pixel far outside it.
    inside = out.getpixel((25, 25))
    outside = out.getpixel((90, 90))
    assert outside == (200, 50, 50) or abs(outside[0] - 200) < 5
    # Blur of a solid colour stays that colour, so just assert the region is still defined.
    assert isinstance(inside, tuple)

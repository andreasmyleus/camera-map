from PIL import Image

from app.pipeline.anonymize import Box


class YoloDetector:
    """Detects faces and license plates. Provide a model trained on those classes.

    Default weights path is a placeholder the project owner sets to a real
    face+plate model (e.g. an open dashcam-anonymizer model).
    """

    def __init__(self, weights: str, *, confidence: float = 0.25) -> None:
        from ultralytics import YOLO

        self._model = YOLO(weights)
        self._confidence = confidence

    def detect(self, image: Image.Image) -> list[Box]:
        results = self._model.predict(image, conf=self._confidence, verbose=False)
        boxes: list[Box] = []
        for result in results:
            for xyxy in result.boxes.xyxy.tolist():
                x1, y1, x2, y2 = (int(round(v)) for v in xyxy)
                boxes.append(Box(x1, y1, x2, y2))
        return boxes

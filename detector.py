from ultralytics import YOLO
from pathlib import Path

MODEL_PATH = Path(__file__).parent / "best.pt"

model = YOLO(str(MODEL_PATH))


def detect_defects(image_path):
    results = model.predict(
        source=image_path,
        conf=0.25,
        verbose=False
    )

    detections = []

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])

            detections.append({
                "class": model.names[class_id],
                "confidence": round(confidence, 3),
                "box": box.xyxy[0].tolist()
            })

    return detections
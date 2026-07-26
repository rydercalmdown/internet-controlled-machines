from ultralytics import YOLO

PERSON_CLASS_ID = 0  # COCO class id for "person" in the pretrained YOLO weights


class PersonDetector:
    def __init__(self, model_path: str, conf_threshold: float):
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold

    def detect(self, frame):
        """Runs inference on a single frame and returns normalized detections.

        The frame itself is discarded by the caller immediately after this call —
        only the numeric/label results below are allowed to leave the local process.

        Returns a dict with:
          - "people": person-only detections (kept for backwards compatibility)
          - "objects": every detected object, of any class, with its label
        """
        height, width = frame.shape[:2]
        results = self.model.predict(
            frame,
            conf=self.conf_threshold,
            verbose=False,
        )[0]

        people = []
        objects = []
        for box in results.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            confidence = float(box.conf[0])
            class_id = int(box.cls[0])
            detection = {
                "x": round(((x1 + x2) / 2) / width, 4),
                "y": round(((y1 + y2) / 2) / height, 4),
                "width": round((x2 - x1) / width, 4),
                "height": round((y2 - y1) / height, 4),
                "confidence": round(confidence, 3),
            }

            objects.append({**detection, "label": results.names[class_id]})
            if class_id == PERSON_CLASS_ID:
                people.append(detection)

        return {"people": people, "objects": objects}

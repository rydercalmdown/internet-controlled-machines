import os
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
)


def _ensure_model(path: str):
    if not os.path.exists(path):
        urllib.request.urlretrieve(MODEL_URL, path)


class PoseDetector:
    """Runs MediaPipe's BlazePose landmarker independently of the YOLO detector.

    Reports full-body keypoints (33 per person) rather than just a bounding box —
    same "no images leave this process" rule applies, only landmark coordinates go out.
    """

    def __init__(self, model_path: str, max_people: int, conf_threshold: float):
        _ensure_model(model_path)
        options = mp_vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            running_mode=mp_vision.RunningMode.IMAGE,
            num_poses=max_people,
            min_pose_detection_confidence=conf_threshold,
        )
        self.landmarker = mp_vision.PoseLandmarker.create_from_options(options)

    def detect(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.landmarker.detect(mp_image)

        return [
            [
                {"x": round(lm.x, 4), "y": round(lm.y, 4), "visibility": round(lm.visibility, 3)}
                for lm in landmarks
            ]
            for landmarks in result.pose_landmarks
        ]

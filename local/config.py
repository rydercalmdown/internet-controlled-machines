import os

from dotenv import load_dotenv

load_dotenv()

RTSP_URL = os.getenv("RTSP_URL", "rtsp://127.0.0.1:8554/stream")
REMOTE_WS_URL = os.getenv("REMOTE_WS_URL", "ws://127.0.0.1:8000/ws/ingest")
INGEST_TOKEN = os.getenv("INGEST_TOKEN", "")
YOLO_MODEL = os.getenv("YOLO_MODEL", "yolov8n.pt")
CONF_THRESHOLD = float(os.getenv("CONF_THRESHOLD", "0.5"))
SEND_FPS = float(os.getenv("SEND_FPS", "5"))

POSE_MODEL = os.getenv("POSE_MODEL", "pose_landmarker_lite.task")
POSE_MAX_PEOPLE = int(os.getenv("POSE_MAX_PEOPLE", "5"))
POSE_CONF_THRESHOLD = float(os.getenv("POSE_CONF_THRESHOLD", "0.5"))

if not INGEST_TOKEN:
    raise RuntimeError("INGEST_TOKEN must be set (see .env.example) — refusing to stream unauthenticated")

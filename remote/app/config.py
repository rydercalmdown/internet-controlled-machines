import os

from dotenv import load_dotenv

load_dotenv()

INGEST_TOKEN = os.getenv("INGEST_TOKEN", "")
STALE_AFTER_SECONDS = float(os.getenv("STALE_AFTER_SECONDS", "10"))

if not INGEST_TOKEN:
    raise RuntimeError("INGEST_TOKEN must be set (see .env.example) — refusing to accept unauthenticated ingest")

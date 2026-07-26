import asyncio
import json
import logging
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse
from starlette.status import WS_1008_POLICY_VIOLATION

from . import config
from .docs_data import ENDPOINTS, render_llms_txt
from .schemas import HealthResponse, ObjectsResponse, PeopleResponse, PosesResponse
from .store import FEEDS, store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("remote")

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="Internet-Controlled Safety — Coordinate API",
    description=(
        "Live people, object, and pose coordinates from a camera that never sends "
        "an image — only numeric detections cross the wire."
    ),
    version="0.1.0",
)

# Public read API: open CORS so any site/dashboard can consume the coordinates.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def _extract_token(websocket: WebSocket) -> str | None:
    auth = websocket.headers.get("authorization", "")
    if auth.startswith("Bearer "):
        return auth.removeprefix("Bearer ")
    return websocket.query_params.get("token")


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def index():
    return (STATIC_DIR / "index.html").read_text()


@app.get("/demo", response_class=HTMLResponse, include_in_schema=False)
async def demo():
    return (STATIC_DIR / "skeletons.html").read_text()


@app.get("/llms.txt", response_class=PlainTextResponse, include_in_schema=False)
async def llms_txt(request: Request):
    """Full API documentation in plain text, meant to be pasted directly into an LLM's context."""
    return render_llms_txt(base_url=str(request.base_url).rstrip("/"))


@app.get("/llms.json", include_in_schema=False)
async def llms_json():
    """Structured endpoint metadata — same content as /llms.txt, for the landing page's cards."""
    return ENDPOINTS


@app.websocket("/ws/ingest")
async def ingest(websocket: WebSocket):
    """The only inbound path. Accepts nothing but small JSON coordinate payloads —
    there is no code path here that reads or stores image/video bytes.
    """
    token = _extract_token(websocket)
    if token != config.INGEST_TOKEN:
        await websocket.close(code=WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    logger.info("Ingest client connected")
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning("Dropped non-JSON ingest message")
                continue

            if "timestamp" not in payload:
                logger.warning("Dropped malformed ingest payload")
                continue
            for feed in FEEDS:
                payload.setdefault(feed, [])

            await store.publish(payload)
    except WebSocketDisconnect:
        logger.info("Ingest client disconnected")


@app.get("/api/health", tags=["read-api"], summary="Liveness check", response_model=HealthResponse)
async def health():
    return {"status": "ok"}


@app.get(
    "/api/people", tags=["read-api"], summary="Latest person positions", response_model=PeopleResponse
)
async def people():
    snapshot = await store.latest()
    return {"timestamp": snapshot["timestamp"], "people": snapshot["people"], "stale": snapshot["stale"]}


@app.get(
    "/api/objects",
    tags=["read-api"],
    summary="Everything YOLO currently recognizes",
    response_model=ObjectsResponse,
)
async def objects():
    snapshot = await store.latest()
    return {"timestamp": snapshot["timestamp"], "objects": snapshot["objects"], "stale": snapshot["stale"]}


@app.get(
    "/api/poses",
    tags=["read-api"],
    summary="Full-body keypoints from MediaPipe",
    response_model=PosesResponse,
)
async def poses():
    """33 keypoints per person, from the concurrent MediaPipe pose pipeline."""
    snapshot = await store.latest()
    return {"timestamp": snapshot["timestamp"], "poses": snapshot["poses"], "stale": snapshot["stale"]}


@app.get("/api/stream", tags=["read-api"], summary="Live Server-Sent Events feed")
async def stream():
    """Server-Sent Events feed of live people + object + pose updates for the public API."""
    queue = store.subscribe()

    async def event_source():
        try:
            while True:
                payload = await queue.get()
                yield f"data: {json.dumps(payload)}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            store.unsubscribe(queue)

    return StreamingResponse(event_source(), media_type="text/event-stream")

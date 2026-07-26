import asyncio
import io
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse

from . import config, renderer
from .canvas import canvas

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("frame-pi")

STATIC_DIR = Path(__file__).parent / "static"


class RateLimiter:
    """Per-connection token bucket. Protects the Pi's single ARMv6 core from
    being overwhelmed by a flood of stroke messages — not content moderation.
    """

    def __init__(self, rate_per_second: float):
        self._rate = rate_per_second
        self._tokens = rate_per_second
        self._last = time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        self._tokens = min(self._rate, self._tokens + (now - self._last) * self._rate)
        self._last = now
        if self._tokens < 1:
            return False
        self._tokens -= 1
        return True


_connections: set[WebSocket] = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(renderer.render_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Internet-Controlled Safety — Paint Frame", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def index():
    return (STATIC_DIR / "index.html").read_text()


@app.get("/api/health")
async def health():
    return {
        "connections": len(_connections),
        "last_pushed_at": renderer.last_pushed_at,
        "seconds_since_push": time.time() - renderer.last_pushed_at if renderer.last_pushed_at else None,
        "render_interval_seconds": config.RENDER_INTERVAL_SECONDS,
    }


@app.get("/api/snapshot.png", include_in_schema=False)
async def snapshot_png():
    buf = io.BytesIO()
    canvas.snapshot().save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")


@app.post("/api/reset")
async def reset(request: Request):
    auth = request.headers.get("authorization", "")
    token = auth.removeprefix("Bearer ") if auth.startswith("Bearer ") else ""
    if token != config.RESET_TOKEN:
        raise HTTPException(status_code=401, detail="invalid or missing reset token")

    canvas.reset()
    await _broadcast({"type": "reset"}, exclude=None)
    asyncio.create_task(renderer.render_once(asyncio.get_running_loop()))
    return {"ok": True}


async def _broadcast(message: dict, exclude: WebSocket | None):
    payload = json.dumps(message)
    dead = []
    for ws in _connections:
        if ws is exclude:
            continue
        try:
            await ws.send_text(payload)
        except Exception:  # noqa: BLE001 - a broken peer shouldn't break the broadcast
            dead.append(ws)
    for ws in dead:
        _connections.discard(ws)


@app.websocket("/ws/draw")
async def ws_draw(websocket: WebSocket):
    await websocket.accept()
    _connections.add(websocket)
    limiter = RateLimiter(config.STROKE_RATE_LIMIT_PER_SECOND)
    logger.info("Client connected (%d total)", len(_connections))

    try:
        await websocket.send_text(json.dumps({"type": "init", "png": canvas.snapshot_png_base64()}))

        while True:
            raw = await websocket.receive_text()
            try:
                message = json.loads(raw)
            except ValueError:
                continue

            if message.get("type") != "stroke":
                continue
            if not limiter.allow():
                continue

            try:
                ok = canvas.draw_stroke(
                    float(message["x0"]),
                    float(message["y0"]),
                    float(message["x1"]),
                    float(message["y1"]),
                    str(message["color"]),
                    int(message.get("size", 4)),
                )
            except (KeyError, TypeError, ValueError):
                continue

            if ok:
                await _broadcast(message, exclude=websocket)
    except WebSocketDisconnect:
        pass
    finally:
        _connections.discard(websocket)
        logger.info("Client disconnected (%d total)", len(_connections))

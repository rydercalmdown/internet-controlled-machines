import base64
import io
import threading

from PIL import Image, ImageDraw

from . import config


class SharedCanvas:
    """The one authoritative raster everyone draws onto. A plain PIL image
    guarded by a lock, not vector strokes — every pixel that will ever exist
    on the physical panel already exists here, so there's no history to
    replay and no compositing beyond drawing one line segment at a time.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._image = Image.new("RGB", (config.CANVAS_WIDTH, config.CANVAS_HEIGHT), "white")
        self._dirty = False

    def draw_stroke(self, x0: float, y0: float, x1: float, y1: float, color: str, size: int) -> bool:
        rgb = config.PALETTE.get(color)
        if rgb is None:
            return False
        size = max(1, min(int(size), 40))
        with self._lock:
            draw = ImageDraw.Draw(self._image)
            draw.line([(x0, y0), (x1, y1)], fill=rgb, width=size, joint="curve")
            draw.ellipse([x1 - size / 2, y1 - size / 2, x1 + size / 2, y1 + size / 2], fill=rgb)
            self._dirty = True
        return True

    def reset(self):
        with self._lock:
            self._image = Image.new("RGB", (config.CANVAS_WIDTH, config.CANVAS_HEIGHT), "white")
            self._dirty = True

    def snapshot(self) -> Image.Image:
        with self._lock:
            return self._image.copy()

    def take_dirty(self) -> bool:
        """Returns whether the canvas changed since the last call, and clears the flag."""
        with self._lock:
            was_dirty = self._dirty
            self._dirty = False
            return was_dirty

    def mark_dirty(self):
        with self._lock:
            self._dirty = True

    def snapshot_png_base64(self) -> str:
        buf = io.BytesIO()
        self.snapshot().save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")


canvas = SharedCanvas()

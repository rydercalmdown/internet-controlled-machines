import os

from dotenv import load_dotenv

load_dotenv()

APP_PORT = int(os.getenv("APP_PORT", "80"))

# The 6 fixed colours the panel can actually show (E-Ink Spectra 6 / E6).
# The frontend's swatches match this exactly, so what's drawn is what ships.
PALETTE = {
    "#000000": (0, 0, 0),
    "#ffffff": (255, 255, 255),
    "#ff0000": (255, 0, 0),
    "#ffff00": (255, 255, 0),
    "#0000ff": (0, 0, 255),
    "#00ff00": (0, 255, 0),
}

CANVAS_WIDTH = int(os.getenv("CANVAS_WIDTH", "800"))
CANVAS_HEIGHT = int(os.getenv("CANVAS_HEIGHT", "480"))

# How often the background job snapshots the canvas to the physical panel,
# and only if it changed since the last push — a full refresh takes
# 12-35s with a visible flash, so this is never driven by every stroke.
RENDER_INTERVAL_SECONDS = float(os.getenv("RENDER_INTERVAL_SECONDS", "45"))

# Set to "1" to skip touching SPI/GPIO entirely and just log what would have
# been pushed — for developing/testing the canvas and WS sync without the
# HAT attached (or before its driver API has been confirmed).
RENDER_DRY_RUN = os.getenv("RENDER_DRY_RUN", "0") == "1"

# Max incoming "stroke" WS messages accepted per connection per second.
# A single ARMv6 core is the thing to protect here, not content.
STROKE_RATE_LIMIT_PER_SECOND = float(os.getenv("STROKE_RATE_LIMIT_PER_SECOND", "40"))

# Bearer token required for POST /api/reset. Owner-only escape hatch,
# not a content-moderation feature.
RESET_TOKEN = os.getenv("RESET_TOKEN", "")

if not RESET_TOKEN:
    raise RuntimeError("RESET_TOKEN must be set (see .env.example) — refusing to expose an unauthenticated reset")

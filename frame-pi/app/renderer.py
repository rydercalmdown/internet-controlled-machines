import asyncio
import logging
import time

from . import config
from .canvas import canvas

logger = logging.getLogger("renderer")

last_pushed_at: float = 0.0
_render_lock = asyncio.Lock()


def _push_to_panel(image) -> None:
    """Blocking, hardware-bound. Never call this directly from the event
    loop — it drives the panel's SPI transfer and can take 12-35s for a
    full refresh. Always go through run_in_executor (see render_once).

    Confirmed against the real driver source (waveshare/e-Paper,
    RaspberryPi_JetsonNano/python/lib/waveshare_epd/epd7in3e.py, vendored
    into ../waveshare_epd): EPD().init() / .display(getbuffer(image)) /
    .sleep(), 800x480. The import is deliberately deferred so RENDER_DRY_RUN
    works on a machine without spidev/gpiozero installed at all.
    """
    from waveshare_epd import epd7in3e  # noqa: PLC0415 - hardware import, deferred on purpose

    epd = epd7in3e.EPD()
    epd.init()
    epd.display(epd.getbuffer(image))
    epd.sleep()


async def render_once(loop: asyncio.AbstractEventLoop) -> None:
    global last_pushed_at

    if not canvas.take_dirty():
        return

    if _render_lock.locked():
        # A push is already in flight; don't start a second one and never
        # overlap two SPI transfers onto the same panel.
        return

    async with _render_lock:
        image = canvas.snapshot()
        try:
            if config.RENDER_DRY_RUN:
                logger.info("RENDER_DRY_RUN=1, skipping panel push (would have pushed %s)", image.size)
            else:
                await loop.run_in_executor(None, _push_to_panel, image)
            last_pushed_at = time.time()
        except Exception:
            logger.exception("Panel push failed — re-arming dirty flag, will retry next cycle")
            canvas.mark_dirty()


async def render_loop() -> None:
    loop = asyncio.get_running_loop()
    logger.info(
        "Render loop starting: every %ss, dry_run=%s",
        config.RENDER_INTERVAL_SECONDS,
        config.RENDER_DRY_RUN,
    )
    while True:
        await asyncio.sleep(config.RENDER_INTERVAL_SECONDS)
        await render_once(loop)

import logging
import time

import cv2

logger = logging.getLogger("capture")


class RtspCapture:
    """Reconnecting wrapper around cv2.VideoCapture for an RTSP (or local webcam) source."""

    def __init__(self, source: str, retry_seconds: float = 3.0):
        # Plain integers ("0", "1") select a local webcam index instead of an RTSP URL.
        self.source = int(source) if source.isdigit() else source
        self.retry_seconds = retry_seconds
        self._cap = None

    def _connect(self):
        logger.info("Connecting to video source: %s", self.source)
        cap = cv2.VideoCapture(self.source)
        if not cap.isOpened():
            cap.release()
            return None
        return cap

    def read(self):
        """Blocks until a frame is available, reconnecting on failure."""
        while True:
            if self._cap is None:
                self._cap = self._connect()
                if self._cap is None:
                    logger.warning("Video source unavailable, retrying in %.1fs", self.retry_seconds)
                    time.sleep(self.retry_seconds)
                    continue

            ok, frame = self._cap.read()
            if not ok:
                logger.warning("Lost video stream, reconnecting")
                self._cap.release()
                self._cap = None
                time.sleep(self.retry_seconds)
                continue

            return frame

    def close(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None

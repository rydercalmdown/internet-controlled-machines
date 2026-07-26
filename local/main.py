import asyncio
import logging
import time

import config
from capture import RtspCapture
from client import CoordinateStreamClient
from detector import PersonDetector
from pose_detector import PoseDetector

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("main")


async def run():
    capture = RtspCapture(config.RTSP_URL)
    detector = PersonDetector(config.YOLO_MODEL, config.CONF_THRESHOLD)
    pose_detector = PoseDetector(config.POSE_MODEL, config.POSE_MAX_PEOPLE, config.POSE_CONF_THRESHOLD)
    client = CoordinateStreamClient(config.REMOTE_WS_URL, config.INGEST_TOKEN)

    loop = asyncio.get_running_loop()
    min_interval = 1.0 / config.SEND_FPS

    logger.info("Starting capture -> detect -> stream loop (frames never leave this process)")
    try:
        while True:
            tick = time.monotonic()

            frame = await loop.run_in_executor(None, capture.read)
            # YOLO and MediaPipe run concurrently on the same frame, in separate threads.
            detections, poses = await asyncio.gather(
                loop.run_in_executor(None, detector.detect, frame),
                loop.run_in_executor(None, pose_detector.detect, frame),
            )
            del frame  # discarded immediately after inference; nothing else touches it

            payload = {"timestamp": time.time(), "poses": poses, **detections}
            await client.send(payload)
            logger.info(
                "Sent %d people, %d object(s), %d pose(s)",
                len(detections["people"]),
                len(detections["objects"]),
                len(poses),
            )

            elapsed = time.monotonic() - tick
            await asyncio.sleep(max(0.0, min_interval - elapsed))
    finally:
        capture.close()
        await client.close()


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logger.info("Stopped.")

import asyncio
import json
import logging

import websockets

logger = logging.getLogger("client")


class CoordinateStreamClient:
    """Outbound-only WebSocket client. Local never accepts inbound connections;
    it always dials out to the remote server, which is the only side reachable
    from the internet.
    """

    def __init__(self, url: str, token: str, retry_seconds: float = 3.0):
        self.url = url
        self.token = token
        self.retry_seconds = retry_seconds
        self._ws = None

    async def _connect(self):
        headers = {"Authorization": f"Bearer {self.token}"}
        self._ws = await websockets.connect(self.url, additional_headers=headers)
        logger.info("Connected to remote ingest at %s", self.url)

    async def send(self, payload: dict):
        while True:
            try:
                if self._ws is None:
                    await self._connect()
                await self._ws.send(json.dumps(payload))
                return
            except Exception as exc:  # noqa: BLE001 - any failure means reconnect
                logger.warning("Send failed (%s), reconnecting to remote", exc)
                await self._close()
                await asyncio.sleep(self.retry_seconds)

    async def _close(self):
        if self._ws is not None:
            await self._ws.close()
            self._ws = None

    async def close(self):
        await self._close()

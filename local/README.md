# local

Reads an RTSP camera, runs YOLOv8 object detection on each frame, and streams
only the resulting coordinates and labels to `remote/` over an outbound
WebSocket — both a person-only list and a full list of everything YOLO
recognizes (any class). No frame, image, or video byte ever leaves this
process — see `main.py`, where the frame is discarded in the same loop
iteration it's decoded in.

## Run

```
cp .env.example .env   # set RTSP_URL, REMOTE_WS_URL, INGEST_TOKEN
make run
```

`make run` creates the venv and installs dependencies on first use (and again
whenever `requirements.txt` changes), then runs the capture loop in the
foreground — Ctrl+C stops it cleanly. Equivalent to running manually:

```
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python main.py
```

`RTSP_URL` defaults to a local RTSP endpoint (`rtsp://127.0.0.1:8554/stream`)
so you can test against something like `mediamtx`/`rtsp-simple-server`
looping a video file. Set it to a real camera URL, or to a plain integer
(e.g. `0`) to use a USB webcam via OpenCV instead.

## Files

- `capture.py` — reconnecting RTSP/webcam reader
- `detector.py` — YOLOv8 detection, normalized to `(x, y, width, height)`; returns both a person-only list and an all-classes `objects` list (each with a `label`)
- `client.py` — reconnecting outbound WebSocket client
- `main.py` — the capture -> detect -> send loop

import json

PREAMBLE = """# Internet-Controlled Safety — Coordinate API

This API publishes live people, object, and body-pose coordinates detected by a
camera on a physically separate machine ("local"). The local process runs YOLO
object detection and MediaPipe pose estimation on its own camera feed and sends
only small JSON payloads of numbers here — it never transmits an image, frame,
or video byte. Everything below this line is data this server holds in memory;
there is no code path anywhere in this service that reads or stores pixels.

All GET endpoints are public and require no authentication. The one exception
is the WebSocket ingest path, which is bearer-token gated and is only meant to
be used by the local capture process, not by API consumers.

Every read endpoint responds with a "stale" boolean: true means no data has
arrived from the local capture process within the last few seconds (i.e. the
camera pipeline is off or disconnected), in which case the data arrays will be
empty. false means the data reflects a live camera within the last moment.
"""

_EXAMPLE_POSE = [
    {"x": 0.503, "y": 0.120, "visibility": 0.99},  # 0 nose
    {"x": 0.512, "y": 0.113, "visibility": 0.97},  # 1 left_eye_inner
    {"x": 0.520, "y": 0.112, "visibility": 0.97},  # 2 left_eye
    {"x": 0.528, "y": 0.113, "visibility": 0.95},  # 3 left_eye_outer
    {"x": 0.494, "y": 0.113, "visibility": 0.97},  # 4 right_eye_inner
    {"x": 0.486, "y": 0.112, "visibility": 0.97},  # 5 right_eye
    {"x": 0.478, "y": 0.113, "visibility": 0.95},  # 6 right_eye_outer
    {"x": 0.541, "y": 0.122, "visibility": 0.90},  # 7 left_ear
    {"x": 0.465, "y": 0.122, "visibility": 0.90},  # 8 right_ear
    {"x": 0.515, "y": 0.145, "visibility": 0.93},  # 9 mouth_left
    {"x": 0.491, "y": 0.145, "visibility": 0.93},  # 10 mouth_right
    {"x": 0.560, "y": 0.220, "visibility": 0.98},  # 11 left_shoulder
    {"x": 0.446, "y": 0.222, "visibility": 0.98},  # 12 right_shoulder
    {"x": 0.585, "y": 0.350, "visibility": 0.91},  # 13 left_elbow
    {"x": 0.420, "y": 0.352, "visibility": 0.91},  # 14 right_elbow
    {"x": 0.600, "y": 0.470, "visibility": 0.85},  # 15 left_wrist
    {"x": 0.405, "y": 0.472, "visibility": 0.85},  # 16 right_wrist
    {"x": 0.605, "y": 0.500, "visibility": 0.70},  # 17 left_pinky
    {"x": 0.400, "y": 0.502, "visibility": 0.70},  # 18 right_pinky
    {"x": 0.604, "y": 0.497, "visibility": 0.71},  # 19 left_index
    {"x": 0.401, "y": 0.499, "visibility": 0.71},  # 20 right_index
    {"x": 0.598, "y": 0.492, "visibility": 0.72},  # 21 left_thumb
    {"x": 0.407, "y": 0.494, "visibility": 0.72},  # 22 right_thumb
    {"x": 0.540, "y": 0.520, "visibility": 0.96},  # 23 left_hip
    {"x": 0.466, "y": 0.521, "visibility": 0.96},  # 24 right_hip
    {"x": 0.535, "y": 0.720, "visibility": 0.90},  # 25 left_knee
    {"x": 0.470, "y": 0.722, "visibility": 0.90},  # 26 right_knee
    {"x": 0.530, "y": 0.930, "visibility": 0.83},  # 27 left_ankle
    {"x": 0.474, "y": 0.932, "visibility": 0.83},  # 28 right_ankle
    {"x": 0.528, "y": 0.955, "visibility": 0.75},  # 29 left_heel
    {"x": 0.476, "y": 0.957, "visibility": 0.75},  # 30 right_heel
    {"x": 0.540, "y": 0.960, "visibility": 0.78},  # 31 left_foot_index
    {"x": 0.463, "y": 0.962, "visibility": 0.78},  # 32 right_foot_index
]

POSE_LANDMARK_NAMES = [
    "nose", "left_eye_inner", "left_eye", "left_eye_outer",
    "right_eye_inner", "right_eye", "right_eye_outer",
    "left_ear", "right_ear", "mouth_left", "mouth_right",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_pinky", "right_pinky",
    "left_index", "right_index", "left_thumb", "right_thumb",
    "left_hip", "right_hip", "left_knee", "right_knee",
    "left_ankle", "right_ankle", "left_heel", "right_heel",
    "left_foot_index", "right_foot_index",
]

ENDPOINTS = [
    {
        "method": "GET",
        "path": "/api/health",
        "title": "Health check",
        "description": "Liveness check for the API process itself. Always returns ok if the server is up — it says nothing about whether a camera is currently streaming.",
        "auth": None,
        "example_request": {"lang": "bash", "code": "curl {base_url}/api/health"},
        "example_response": {"status": "ok"},
        "notes": [],
    },
    {
        "method": "GET",
        "path": "/api/people",
        "title": "Latest person positions",
        "description": "The most recent snapshot of every person YOLO detected in the camera's frame. Bounding boxes only — no images, no identity, no tracking IDs across frames.",
        "auth": None,
        "example_request": {"lang": "bash", "code": "curl {base_url}/api/people"},
        "example_response": {
            "timestamp": 1785000000.0,
            "people": [
                {"x": 0.5031, "y": 0.4976, "width": 0.1823, "height": 0.5721, "confidence": 0.87},
            ],
            "stale": False,
        },
        "notes": [
            "x, y: normalized center of the bounding box (0-1, relative to the camera frame's width/height).",
            "width, height: normalized box size (0-1).",
            "confidence: YOLO's detection confidence (0-1).",
            "stale=true means no recent data — people will be an empty list, not a real 'zero people' reading.",
        ],
    },
    {
        "method": "GET",
        "path": "/api/objects",
        "title": "Everything YOLO currently recognizes",
        "description": "Same detection pass as /api/people, but unfiltered — every object class YOLO recognizes (any of the 80 COCO classes), each labeled. People appear here too, labeled 'person'.",
        "auth": None,
        "example_request": {"lang": "bash", "code": "curl {base_url}/api/objects"},
        "example_response": {
            "timestamp": 1785000000.0,
            "objects": [
                {"x": 0.5031, "y": 0.4976, "width": 0.1823, "height": 0.5721, "confidence": 0.87, "label": "person"},
                {"x": 0.211, "y": 0.706, "width": 0.104, "height": 0.152, "confidence": 0.63, "label": "chair"},
            ],
            "stale": False,
        },
        "notes": [
            "Same field meanings as /api/people, plus label (a COCO class name such as 'person', 'chair', 'cup', 'laptop').",
            "stale=true means objects will be an empty list.",
        ],
    },
    {
        "method": "GET",
        "path": "/api/poses",
        "title": "Full-body keypoints (MediaPipe)",
        "description": "Runs concurrently with YOLO on the same frame via MediaPipe's BlazePose model. Each detected person is represented as an ordered array of 33 keypoints (skeleton joints) instead of just a bounding box — useful for posture/motion analysis, not just 'where is someone'.",
        "auth": None,
        "example_request": {"lang": "bash", "code": "curl {base_url}/api/poses"},
        "example_response": {
            "timestamp": 1785000000.0,
            "poses": [_EXAMPLE_POSE],
            "stale": False,
        },
        "notes": [
            "poses is an array of people; each person is an array of exactly 33 landmarks, always in the same fixed order (index 0 = nose, 11/12 = shoulders, 23/24 = hips, 27/28 = ankles, etc — the standard BlazePose layout).",
            "x, y: normalized position (0-1). visibility: how confident the model is this joint is actually visible (0-1) — filter out low-visibility joints before drawing a skeleton.",
            "There is no identity/tracking across frames — pose N in this frame is not guaranteed to be the same physical person as pose N in the previous frame.",
        ],
    },
    {
        "method": "GET",
        "path": "/api/stream",
        "title": "Live updates (Server-Sent Events)",
        "description": "A persistent SSE connection that pushes a new event every time the local process sends fresh data — combines people, objects, and poses into one event, so you don't need to poll three separate endpoints.",
        "auth": None,
        "example_request": {"lang": "bash", "code": "curl -N {base_url}/api/stream"},
        "example_response": {
            "timestamp": 1785000000.0,
            "people": [{"x": 0.5031, "y": 0.4976, "width": 0.1823, "height": 0.5721, "confidence": 0.87}],
            "objects": [{"x": 0.5031, "y": 0.4976, "width": 0.1823, "height": 0.5721, "confidence": 0.87, "label": "person"}],
            "poses": [_EXAMPLE_POSE],
            "stale": False,
        },
        "notes": [
            "Standard SSE framing: each event is a line 'data: <json>\\n\\n'. The JSON body has the same shape as combining all three GET endpoints into one object.",
            "Browsers can consume this natively via `new EventSource(url)`; it auto-reconnects on drop.",
        ],
    },
    {
        "method": "WS",
        "path": "/ws/ingest",
        "title": "Ingest (protected — for the local capture process only)",
        "description": "The only inbound path in this system. The local capture process connects here and pushes JSON payloads; this server never initiates a connection to a camera or to local. Not intended for API consumers — documented here for completeness.",
        "auth": "Bearer token, either an 'Authorization: Bearer <token>' header or a '?token=' query param. Connections with a missing/wrong token are rejected before the WebSocket upgrade completes (HTTP 403).",
        "example_request": {
            "lang": "python",
            "code": (
                "import websockets, json\n"
                "async with websockets.connect(\n"
                "    '{ws_base_url}/ws/ingest',\n"
                "    additional_headers={{'Authorization': 'Bearer <token>'}},\n"
                ") as ws:\n"
                "    await ws.send(json.dumps({{\n"
                "        'timestamp': 1785000000.0,\n"
                "        'people': [...], 'objects': [...], 'poses': [...],\n"
                "    }}))"
            ),
        },
        "example_response": None,
        "notes": [
            "The payload this endpoint accepts has the same shape as an /api/stream event: timestamp plus people/objects/poses arrays (any of the three may be omitted and default to empty).",
            "There is no response payload — this is fire-and-forget publishing. Read the data back via /api/people, /api/objects, /api/poses, or /api/stream.",
        ],
    },
]


def render_llms_txt(base_url: str) -> str:
    ws_base_url = base_url.replace("https://", "wss://").replace("http://", "ws://")

    lines = [PREAMBLE, f"Base URL: {base_url}\n", "---\n"]
    for ep in ENDPOINTS:
        lines.append(f"## {ep['method']} {ep['path']} — {ep['title']}\n")
        lines.append(ep["description"] + "\n")
        if ep["auth"]:
            lines.append(f"Auth: {ep['auth']}\n")
        code = ep["example_request"]["code"].format(base_url=base_url, ws_base_url=ws_base_url)
        lines.append(f"Example request ({ep['example_request']['lang']}):\n{code}\n")
        if ep["example_response"] is not None:
            lines.append("Example response:\n" + json.dumps(ep["example_response"], indent=2) + "\n")
        for note in ep["notes"]:
            lines.append(f"- {note}")
        lines.append("\n---\n")
    return "\n".join(lines)

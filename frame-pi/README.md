# frame-pi

FastAPI app that runs *on* a Raspberry Pi Zero W, wired to a Waveshare
RPi-Zero-PhotoPainter HAT (7.3", 800×480, 6-colour E-Ink Spectra e-paper).
Multiple people draw on one shared canvas live over WebSocket; a background
job periodically snapshots that canvas onto the physical panel.

This app is the thing being tunneled by `../frame-droplet` — see that
project's README, and `../examples/reverse-proxy-tunnel` for the underlying
pattern. The app itself binds to `127.0.0.1` only; it's never reachable
directly from the Pi's Wi-Fi interface, only through the tunnel.

## Why not push every stroke straight to the panel?

The panel only supports a full-frame refresh — there's no partial-refresh
mode — and one refresh takes 12–35 seconds with a visible flash/wipe. So the
web canvas is fully live for browsers (every stroke is broadcast to everyone
else instantly), but the physical panel only gets updated from a snapshot of
it every `RENDER_INTERVAL_SECONDS`, and only if something actually changed.
The 6 colour swatches in the UI are exactly the 6 colours the panel can show,
so there's no dithering surprise between what you draw and what ships.

## Endpoints

- `WS /ws/draw` — connect to draw; sends an `init` snapshot on connect, then
  streams/receives small `{"type":"stroke", x0,y0,x1,y1,color,size}` deltas
- `GET /` — the paint UI
- `GET /api/snapshot.png` — current canvas as a PNG
- `GET /api/health` — connection count, time since last panel push
- `POST /api/reset` — bearer-token gated (`RESET_TOKEN`); clears the canvas
  and forces an immediate panel push. Owner-only escape hatch — there's no
  content filtering in front of the shared canvas by design.

## Run (without the HAT attached, or before its driver API is confirmed)

```
cp .env.example .env   # set RESET_TOKEN; leave RENDER_DRY_RUN=1
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

With `RENDER_DRY_RUN=1`, the render loop logs what it would have pushed
instead of touching SPI/GPIO — enough to develop and test the canvas and
WebSocket sync from a laptop.

## Wiring up the real panel

`app/renderer.py` assumes Waveshare's standard e-Paper Raspberry Pi library
shape (`from waveshare_epd import epd7in3e`, `EPD().init()` /
`.display(epd.getbuffer(image))` / `.sleep()`) — the module name expected
for this specific HAT, but **confirm it against whatever demo code actually
ships with the HAT** before relying on it:

1. Pull Waveshare's demo code for the RPi-Zero-PhotoPainter onto the Pi and
   check the exact module/class it uses.
2. Vendor that `waveshare_epd` (or equivalently named) library alongside
   this app, and add `spidev`, `numpy`, `gpiozero` to `requirements.txt`.
3. Set `RENDER_DRY_RUN=0` and confirm a real push lands on the panel.
4. The service user needs to be in the Pi's `spi`, `gpio`, and `i2c` groups
   or the driver gets `Permission denied` on `/dev/spidev0.0`/`/dev/gpiomem`
   — the ansible playbook in `../ansible` handles this.

## Deploying with Ansible

See `ansible/README.md`-equivalent notes inline in `ansible/group_vars/all.yml`.
In short: `cd ansible && cp inventory.ini.example inventory.ini` — edit it with
your Pi's real hostname/user, then
`ansible-playbook -i inventory.ini playbook.yml` —
deploys the app as a loopback-only systemd service, then applies the same
autossh-tunnel pattern as `../examples/reverse-proxy-tunnel/pi` (generate a
keypair, trust the droplet's host key, hold open a reverse tunnel) pointed
at `../frame-droplet`.

## Threat model notes

The shared canvas has no content filtering — whatever gets drawn is what
renders, on a timer, on a physical object in someone's home. The only
guardrails are technical: a per-connection rate limit on stroke messages (so
a flood can't overwhelm the Pi's single core) and the owner-only
`/api/reset`. If you take this further, add moderation before you make the
URL public.

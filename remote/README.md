# remote

FastAPI service that ingests coordinate updates from `local/` over a
token-gated WebSocket and republishes the latest snapshot as a public API.

## Endpoints

- `WS /ws/ingest` — bearer-token-protected, accepts `{"timestamp": ..., "people": [...], "objects": [...]}`
- `GET /api/people` — latest person-position snapshot (public)
- `GET /api/objects` — latest snapshot of everything YOLO currently recognizes, any class, each with a `label` (public)
- `GET /api/stream` — Server-Sent Events feed of live updates, includes both `people` and `objects` on every event (public)
- `GET /api/health` — liveness check

## Local run (no droplet needed)

```
cp .env.example .env   # set INGEST_TOKEN
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Deploying to a DigitalOcean droplet with Ansible

1. Create a droplet (Ubuntu 22.04+), point a DNS record at it if you want
   automatic HTTPS.
2. `cd ansible && cp inventory.ini.example inventory.ini`, then edit
   `inventory.ini` with the droplet's real IP (this file is gitignored so
   it never gets committed).
3. Edit `ansible/group_vars/all.yml`:
   - `domain_name`: leave blank for plain HTTP on port 80, or set a DNS name
     for automatic HTTPS via Caddy.
   - `ingest_token`: set a long random value (don't commit real secrets —
     prefer `--extra-vars` or `ansible-vault` for anything beyond a demo).
4. Run it:

   ```
   cd ansible
   ansible-playbook -i inventory.ini playbook.yml
   ```

This installs Python, creates a dedicated `coordapi` system user, deploys the
app into a venv under `/opt/coord-api`, runs it as a systemd service bound to
`127.0.0.1` only, and puts Caddy in front of it as the sole public-facing
listener on 80/443. `ufw` is locked down to just SSH/HTTP/HTTPS.

To roll a new ingest token or redeploy code changes, just re-run the
playbook — it's idempotent and restarts the service when config changes.

# reverse-proxy-tunnel

Example Ansible playbooks for serving a site from a Raspberry Pi at home
without opening any port on your home router. A DigitalOcean droplet is the
only thing with a public IP and open ports; the Pi dials out to it with a
reverse SSH tunnel and the droplet proxies public traffic back down that
tunnel.

```
Browser --> https://yourdomain.com (droplet:443)
        --> nginx on the droplet (TLS termination)
        --> proxy_pass --> 127.0.0.1:8080 (droplet)
        --> [far end of the reverse SSH tunnel]
        --> Pi's 127.0.0.1:80
        --> your app
```

The Pi never accepts an inbound connection from the internet — it only ever
connects out to the droplet. Your home router stays fully closed.

## What runs where

**`droplet/`** — the public-facing box:
- nginx: TLS termination + reverse proxy to the loopback port the tunnel lands on
- certbot: issues/renews the Let's Encrypt cert via the HTTP-01 webroot challenge
- sshd: accepts the Pi's reverse tunnel, locked down via a `Match User` block
  so the tunnel account can only forward a port — no shell, no SFTP, no X11
- ufw + fail2ban: only 22/80/443 open, brute-force protection on sshd

**`pi/`** — the origin box, at home:
- autossh, wrapped in a systemd unit, holding open `-R 8080:localhost:80` to
  the droplet and auto-reconnecting on any blip
- ufw (SSH allowed from your LAN only, everything else denied — the tunnel
  itself needs no inbound rule since it's an outbound connection),
  fail2ban, unattended-upgrades

Your actual site/app isn't part of either playbook — point `local_app_port`
in `pi/group_vars/all.yml` at wherever it's already listening on the Pi.

## Requirements

The droplet playbook uses `ansible.posix.authorized_key`. Install it once:

```
ansible-galaxy collection install -r droplet/requirements.yml
```

## Deploy order

1. **Droplet first, without a Pi key yet, is fine to skip on run 1** — or
   just deploy the Pi playbook first to generate its keypair:

   ```
   cd pi
   ansible-playbook -i inventory.ini playbook.yml
   ```

   This creates `/home/pi/.ssh/tunnel_key` (if missing) and prints the
   public key. The autossh service will fail to connect until the droplet
   trusts that key — that's expected on this first run.

2. Edit `droplet/group_vars/all.yml`:
   - `domain_name` / `letsencrypt_email` — your real DNS name (pointed at
     the droplet's IP) and an email for renewal notices. Leave `domain_name`
     blank to stay on plain HTTP while you test the tunnel.
   - `pi_ssh_public_key` — paste in the public key printed in step 1.
   - `tunnel_port` — must match `remote_tunnel_port` in `pi/group_vars/all.yml`.

3. Edit `droplet/inventory.ini` with the droplet's IP, then run it:

   ```
   cd droplet
   ansible-playbook -i inventory.ini playbook.yml
   ```

4. Re-run the Pi playbook (or just restart the service) now that the
   droplet trusts its key:

   ```
   cd pi
   ansible-playbook -i inventory.ini playbook.yml
   ```

5. Visit `https://yourdomain.com` — traffic should be flowing all the way
   through: droplet nginx → tunnel → Pi.

Both playbooks are idempotent; re-run either after changing `group_vars` or
templates and only what changed gets touched/restarted.

## Notes

- Don't commit real values for `pi_ssh_public_key`, `domain_name`, or IPs to
  version control if this ever stops being a demo — use `--extra-vars` or
  `ansible-vault` instead.
- Alternatives to this reverse-SSH-tunnel approach — same "Pi dials out,
  nothing is port-forwarded" principle — include WireGuard (sturdier,
  reconnect handling built into the protocol) and Cloudflare Tunnel or
  Tailscale Funnel (no droplet needed at all, but you're routing traffic
  through that vendor).

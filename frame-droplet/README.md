# frame-droplet

The public-facing half of the paint frame demo — a dedicated DigitalOcean
droplet that does nothing but terminate TLS and reverse-proxy to a loopback
port, and accept a restricted inbound SSH tunnel from the Pi that lands on
that same port. No application code runs here at all; the actual paint app
lives on the Pi (`../frame-pi`) and is only ever reached through the tunnel.

This is the same pattern as `../examples/reverse-proxy-tunnel/droplet` —
copied, not modified — deployed to its own droplet, kept isolated from the
existing `remote/` (coord-api) droplet on purpose.

```
Browser --> https://paint.yourdomain.com (this droplet:443)
        --> nginx (TLS termination)
        --> proxy_pass --> 127.0.0.1:8090 (this droplet)
        --> [far end of the reverse SSH tunnel]
        --> Pi's 127.0.0.1:8000
        --> ../frame-pi app
```

## Requirements

```
ansible-galaxy collection install -r ansible/requirements.yml
```

## Deploy order

1. Deploy `../frame-pi/ansible` first (or at least its tunnel-keygen tasks)
   to generate the Pi's tunnel keypair — it prints the public key. The
   autossh service on the Pi will fail to connect until this droplet trusts
   that key, which is expected before step 3.
2. Edit `ansible/group_vars/all.yml`:
   - `domain_name` / `letsencrypt_email` — a real DNS name pointed at this
     droplet's IP, and an email for renewal notices. Leave `domain_name`
     blank to test over plain HTTP first.
   - `pi_ssh_public_key` — paste in the key printed in step 1.
   - `tunnel_port` — must match `remote_tunnel_port` in
     `../frame-pi/ansible/group_vars/all.yml`.
3. Edit `ansible/inventory.ini` with the droplet's IP, then run it:

   ```
   cd ansible
   ansible-playbook -i inventory.ini playbook.yml
   ```

4. Re-run `../frame-pi/ansible/playbook.yml` (or just restart its
   `autossh-tunnel` service) now that this droplet trusts its key.
5. Visit `https://paint.yourdomain.com` — traffic should flow all the way
   through: this droplet's nginx → tunnel → Pi → paint app.

Idempotent — re-run after changing `group_vars` or templates and only
what changed gets touched/restarted.

## Notes

Don't commit real values for `pi_ssh_public_key`, `domain_name`, or the
droplet's IP if this stops being a demo — use `--extra-vars` or
`ansible-vault` instead.

# Part 1 — Automated Deployment of a Metrics Collector Service

Automated deployment of a lightweight HTTP health service using **PyInfra** and **systemd**.

## Project Structure

```
part1_pyinfra/
├── metrics_collector.py       # Python HTTP server exposing /health endpoint
├── metrics-collector.service  # systemd unit file for service management
├── deploy.py                  # PyInfra deployment operations
├── hosts.py                   # PyInfra inventory (target hosts)
└── README.md                  # This file
```

## Components

| File | Description |
|------|-------------|
| `metrics_collector.py` | Minimal HTTP server using Python's `http.server`. Exposes `/health` → `{"status": "ok"}` on port 8080. |
| `metrics-collector.service` | systemd unit: starts at boot, restarts on crash (`Restart=always`), logs to journal. |
| `deploy.py` | PyInfra script: creates `/opt/metrics-collector/`, copies files, reloads systemd, enables service. |
| `hosts.py` | Inventory file defining target hosts (currently `@local` for testing). |

## Prerequisites

- Python 3 (tested with `/usr/bin/python3` on Ubuntu 22.04)
- PyInfra 3.x (`pipx install pyinfra`)
- Linux with systemd
- sudo privileges available (used internally by PyInfra operations)

## Quick Start

### 1. Run Locally (Development)

```bash
# Start the server directly
python3 part1_pyinfra/metrics_collector.py

# Test the endpoint (in another terminal)
curl http://localhost:8080/health
# Expected: {"status": "ok"}
```

### 2. Deploy with PyInfra (Production)

```bash
# Deploy to target hosts defined in hosts.py
pyinfra part1_pyinfra/hosts.py part1_pyinfra/deploy.py

# For non-interactive deployment
pyinfra part1_pyinfra/hosts.py part1_pyinfra/deploy.py -y
```

The `-y` flag skips the interactive change confirmation prompt.

### 3. Verify the Service

```bash
# Check service status
systemctl status metrics-collector.service

# View logs
journalctl -u metrics-collector.service -f

# Test the endpoint
curl http://localhost:8080/health
```

## Testing

### Manual Tests

```bash
# 1. Health endpoint returns correct JSON
curl -s http://localhost:8080/health | grep -q '"status": "ok"' && echo "PASS" || echo "FAIL"

# 2. Service is running
systemctl is-active metrics-collector.service

# 3. Service is enabled (starts at boot)
systemctl is-enabled metrics-collector.service

# 4. Test restart behavior (kill the process, it should restart)
sudo systemctl kill metrics-collector.service
sleep 2
systemctl is-active metrics-collector.service  # Should be "active"
```

### Idempotency Test

Run PyInfra twice—second run should report "No changes":

```bash
pyinfra part1_pyinfra/hosts.py part1_pyinfra/deploy.py -y
pyinfra part1_pyinfra/hosts.py part1_pyinfra/deploy.py -y
# Expected: "Grand total ... No Change: 5"
```

## Targeting Multiple Hosts

> **Note:** For local testing, only one `@local` target is supported by PyInfra.
> Logical host groups are used in `hosts.py` to preserve the multi-host intent of the assignment.

To deploy to real servers, update `hosts.py`:

```python
# Production example
hosts = [
    "server1.example.com",
    "server2.example.com",
]
```

Ensure SSH access is configured (key-based auth recommended).

## Design Decisions

1. **stdlib-only server**: Uses `http.server` instead of Flask to minimize dependencies.
2. **Idempotent operations**: All PyInfra operations are safe to re-run.
3. **Conditional reload**: `systemd.daemon_reload` only runs when the unit file changes.
4. **Journal logging**: Service logs go to systemd journal for centralized log management.
5. **`/opt/` deployment path**: Standard location for third-party/optional software.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Port 8080 already in use | `sudo lsof -i :8080` to find and kill the process |
| Permission denied | Ensure PyInfra runs with `_sudo=True` (already configured) |
| Service not starting | Check logs: `journalctl -u metrics-collector.service -e` |
| PyInfra SSH errors | Verify SSH connectivity: `ssh user@server1` |

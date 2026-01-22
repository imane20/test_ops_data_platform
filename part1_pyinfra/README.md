# Part 1 — PyInfra + systemd + Python health service

This folder contains:
- `metrics_collector.py`: lightweight HTTP health/metrics service
- `metrics-collector.service`: systemd unit file to run the service
- `hosts.py` and `deploy.py`: PyInfra inventory + deploy script
- `pyproject.toml`: Python packaging/tooling (dependencies, formatting)

## How to run locally (dev)
1) Create venv and install deps
2) Run the service
3) Check `/health` endpoint

## How to run as a service (systemd)
1) Install the unit file
2) Enable + start the service
3) Check status and logs

## How to provision with PyInfra
1) Configure hosts
2) Run deploy

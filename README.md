# Test Technique — Ingénieur(e) Data Platform Ops

Technical assessment covering system automation and modern data infrastructure.

## Overview

| Part | Topic | Technologies |
|------|-------|--------------|
| [Part 1](part1_pyinfra/README.md) | Automated service deployment | Python, systemd, PyInfra |
| [Part 2](part2_k8s_clickhouse/README.md) | ClickHouse on Kubernetes | Kubernetes, ClickHouse, Python |

## Project Structure

```
test_ops_data_platform/
├── part1_pyinfra/                 # Old School: systemd + PyInfra automation
│   ├── metrics_collector.py      # HTTP health service
│   ├── metrics-collector.service # systemd unit
│   ├── deploy.py                 # PyInfra deployment script
│   ├── hosts.py                  # Target inventory
│   └── README.md
│
├── part2_k8s_clickhouse/          # New School: Kubernetes + ClickHouse
│   ├── clickhouse-deployment.yaml
│   ├── clickhouse-service.yaml
│   ├── configmap.yaml            # (optional)
│   ├── send_metrics.py           # Metrics ingestion script
│   └── README.md
│
└── README.md                      # This file
```

## Prerequisites

- **Python 3** (tested on Ubuntu 22.04)
- **PyInfra 3.x** — `pipx install pyinfra`
- **kubectl** — configured for a local cluster
- **Kubernetes cluster** — Minikube, k3d, or Docker Desktop

## Quick Start

### Part 1: Deploy Metrics Collector

```bash
# Test locally
python3 part1_pyinfra/metrics_collector.py &
curl http://localhost:8080/health

# Deploy with PyInfra
pyinfra part1_pyinfra/hosts.py part1_pyinfra/deploy.py -y
```

### Part 2: Deploy ClickHouse + Ingest Data

```bash
# Deploy ClickHouse
kubectl apply -f part2_k8s_clickhouse/clickhouse-deployment.yaml
kubectl apply -f part2_k8s_clickhouse/clickhouse-service.yaml
kubectl wait --for=condition=ready pod -l app=clickhouse --timeout=120s

# Port-forward and insert 10 rows (auto-creates table)
kubectl port-forward svc/clickhouse 8123:8123 &
python3 part2_k8s_clickhouse/send_metrics.py

# Verify: should return 10
curl "http://localhost:8123/?query=SELECT+count()+FROM+job_metrics"
```

## Design Principles

- **Idempotency**: All automation scripts are safe to re-run
- **Minimal dependencies**: stdlib where possible, avoid heavyweight frameworks
- **Production-ready patterns**: Proper logging, restart policies, persistent storage
- **Clean code**: Type hints, docstrings, meaningful names

## Evaluation Criteria

| Competency | Focus |
|------------|-------|
| Python | Clean, functional code |
| systemd | Proper configuration, journald logging |
| PyInfra | Idempotent automation |
| Kubernetes | Correct YAML, functional deployment |
| ClickHouse | Table creation, successful ingestion |
| Ops | Logging, debugging, robustness |

---

*Refer to individual part READMEs for detailed instructions and troubleshooting.*

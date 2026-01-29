# Part 2 — ClickHouse on Kubernetes with Metrics Ingestion

Deploy ClickHouse on Kubernetes and ingest simulated job metrics via HTTP.

## Project Structure

```
part2_k8s_clickhouse/
├── clickhouse-deployment.yaml   # StatefulSet for ClickHouse instance
├── clickhouse-service.yaml      # Service exposing ClickHouse ports
├── configmap.yaml               # (Optional) Custom ClickHouse configuration
├── send_metrics.py              # Python script to generate and insert metrics
└── README.md                    # This file
```

## Components

| File | Description |
|------|-------------|
| `clickhouse-deployment.yaml` | StatefulSet with 1 replica, persistent volume for `/var/lib/clickhouse`. |
| `clickhouse-service.yaml` | ClusterIP/NodePort exposing HTTP (8123) and native (9000) ports. |
| `configmap.yaml` | Optional: single custom setting override (`max_execution_time`, `log_queries`). Not required for demo. |
| `send_metrics.py` | Auto-creates table, generates random `job_metrics` rows, inserts via HTTP. Supports `--rows N` and `--create-table` flags. |

## Prerequisites

- Kubernetes cluster (Minikube, k3d, Docker Desktop, or similar)
- `kubectl` configured to access the cluster
- Python 3 with `requests` library (`pip install requests`)

## Quick Start

> **Note:** All resources are deployed in the `default` namespace. To use a dedicated namespace, add `-n <namespace>` to all `kubectl` commands.

### 1. Deploy ClickHouse

```bash
# Apply Kubernetes manifests
kubectl apply -f part2_k8s_clickhouse/clickhouse-deployment.yaml
kubectl apply -f part2_k8s_clickhouse/clickhouse-service.yaml

# Wait for pod to be ready
kubectl wait --for=condition=ready pod -l app=clickhouse --timeout=120s
```

### 2. Insert Metrics (10 rows)

```bash
# Port-forward to access ClickHouse locally
kubectl port-forward svc/clickhouse 8123:8123 &

# Run the script: creates table + inserts 10 rows
python3 part2_k8s_clickhouse/send_metrics.py

# Verify: should return 10
curl "http://localhost:8123/?query=SELECT+count()+FROM+job_metrics"
```

That's it — the script automatically creates the `job_metrics` table before inserting.

## Optional Features

### Insert more rows

```bash
python3 part2_k8s_clickhouse/send_metrics.py --rows 50
```

### Create table only (no insert)

```bash
python3 part2_k8s_clickhouse/send_metrics.py --create-table
```

### Apply custom ClickHouse config

```bash
kubectl apply -f part2_k8s_clickhouse/configmap.yaml
# Note: requires StatefulSet restart to pick up changes
kubectl rollout restart statefulset clickhouse
```

### Manual table creation (alternative to script)

```bash
curl -X POST "http://localhost:8123/" --data-binary @- <<'SQL'
CREATE TABLE IF NOT EXISTS job_metrics (
    job_id String,
    timestamp DateTime,
    duration_sec UInt32,
    success Bool
) ENGINE = MergeTree
ORDER BY (job_id, timestamp)
SQL
```

---

## Testing

### Verify Deployment

```bash
# Check pod status
kubectl get pods -l app=clickhouse

# Check service
kubectl get svc clickhouse

# Check persistent volume claim
kubectl get pvc
```

### Verify Data Ingestion

```bash
# Count rows
curl "http://localhost:8123/?query=SELECT+count()+FROM+job_metrics"

# Sample data
curl "http://localhost:8123/?query=SELECT+*+FROM+job_metrics+LIMIT+5+FORMAT+Pretty"

# Check for successful jobs
curl "http://localhost:8123/?query=SELECT+count()+FROM+job_metrics+WHERE+success=1"
```

### Full End-to-End Test

```bash
# 1. Deploy (excludes configmap by default — it's optional)
kubectl apply -f part2_k8s_clickhouse/clickhouse-deployment.yaml
kubectl apply -f part2_k8s_clickhouse/clickhouse-service.yaml

# 2. Wait for ready
kubectl wait --for=condition=ready pod -l app=clickhouse --timeout=120s

# 3. Port-forward
kubectl port-forward svc/clickhouse 8123:8123 &
sleep 2

# 4. Create table + insert data (automatic)
python3 part2_k8s_clickhouse/send_metrics.py

# 5. Verify
curl -s "http://localhost:8123/?query=SELECT+count()+FROM+job_metrics" | grep -q "10" && echo "PASS" || echo "FAIL"
```

## Table Schema

```sql
CREATE TABLE job_metrics (
    job_id String,         -- Unique job identifier (e.g., "job_abc123")
    timestamp DateTime,    -- When the job ran
    duration_sec UInt32,   -- Job duration in seconds
    success Bool           -- Whether the job succeeded
) ENGINE = MergeTree
ORDER BY (job_id, timestamp)
```

**Design choices:**
- `MergeTree` engine: optimal for time-series analytics, supports efficient ordering.
- `ORDER BY (job_id, timestamp)`: enables fast filtering by job and time range.

## Accessing ClickHouse

| Method | Command |
|--------|---------|
| Port-forward | `kubectl port-forward svc/clickhouse 8123:8123` |
| NodePort | `curl http://<node-ip>:<nodeport>/` |
| In-cluster | `curl http://clickhouse.default.svc.cluster.local:8123/` |

## Design Decisions

1. **StatefulSet over Deployment**: Provides stable network identity and persistent storage for database workloads.
2. **HTTP interface (8123)**: Simple, curl-friendly, no client library required.
3. **TabSeparated format**: Lightweight, efficient for bulk inserts.
4. **MergeTree engine**: Standard choice for analytics, handles high write throughput.
5. **Minimal resources**: 256Mi memory, suitable for local testing (adjust for production).
6. **Default StorageClass**: Persistent storage uses the cluster's default StorageClass, intended for local testing only.
7. **Simple ingestion script**: `send_metrics.py` demonstrates HTTP ingestion; not production-grade batching.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Pod pending (no storage) | Check StorageClass: `kubectl get sc` — use `hostPath` for Minikube |
| Connection refused | Ensure port-forward is running: `kubectl port-forward svc/clickhouse 8123:8123` |
| Table doesn't exist | Script auto-creates it; if manual: `python3 send_metrics.py --create-table` |
| Python requests error | Install requests: `pip install requests` |
| Permission denied | Check ClickHouse logs: `kubectl logs -l app=clickhouse` |

## Cleanup

```bash
# Delete all resources
kubectl delete -f part2_k8s_clickhouse/

# Verify cleanup
kubectl get pods,svc,pvc -l app=clickhouse
```

# Design Decisions & Alternatives

This document explains the rationale behind every significant technical choice in this project, along with the alternatives considered and why they were rejected.

---

## Table of Contents

- [Part 1: Metrics Collector Service](#part-1-metrics-collector-service)
  - [HTTP Framework](#http-framework)
  - [Deployment Automation Tool](#deployment-automation-tool)
  - [Service Manager](#service-manager)
  - [Deployment Path](#deployment-path)
  - [Logging Strategy](#logging-strategy)
- [Part 2: ClickHouse on Kubernetes](#part-2-clickhouse-on-kubernetes)
  - [Database Choice](#database-choice)
  - [Kubernetes Workload Type](#kubernetes-workload-type)
  - [Storage Engine](#storage-engine)
  - [Client Protocol](#client-protocol)
  - [Data Insertion Format](#data-insertion-format)
  - [Service Type](#service-type)
  - [Deployment Method](#deployment-method)
  - [Python Client Library](#python-client-library)
- [Cross-Cutting Decisions](#cross-cutting-decisions)
  - [Python Version & Dependencies](#python-version--dependencies)
  - [Project Structure](#project-structure)
  - [Error Handling Philosophy](#error-handling-philosophy)

---

## Part 1: Metrics Collector Service

### HTTP Framework

**Decision:** Python's built-in `http.server` module

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Flask** | Popular, extensive ecosystem, easy routing | External dependency, heavier footprint | Overkill for a single `/health` endpoint; adds unnecessary dependency |
| **FastAPI** | Modern async, auto-generated docs, type hints | External dependency, requires `uvicorn` or similar ASGI server | Too heavyweight for this use case; introduces complexity |
| **aiohttp** | Async, good performance | External dependency, async complexity | Single endpoint doesn't benefit from async; adds mental overhead |
| **Tornado** | Built-in async, battle-tested | External dependency, less common | Unnecessary complexity for synchronous health check |

**Rationale:**
- Zero external dependencies aligns with the assignment's emphasis on minimal footprint
- `http.server` is part of the Python standard library, guaranteed to work on any Python installation
- For a simple health endpoint returning static JSON, there's no performance or feature requirement that justifies a framework
- Demonstrates understanding that **the simplest solution that works is often the best**

---

### Deployment Automation Tool

**Decision:** PyInfra

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Ansible** | Industry standard, massive community, YAML-based | Heavyweight, requires inventory files, steeper learning curve for simple tasks | Overly complex for deploying a single service; YAML can be verbose |
| **Fabric** | Python-native, simple SSH execution | Lower-level, requires manual idempotency, less declarative | No built-in idempotency; would require writing more boilerplate |
| **SaltStack** | Powerful, event-driven architecture | Requires master/minion setup, heavyweight | Massive overkill; designed for large-scale infrastructure |
| **Shell scripts** | Universal, no dependencies | No idempotency, error-prone, no parallelism | Fragile; re-running scripts can break things |
| **Pulumi/Terraform** | Infrastructure as Code, state management | Designed for cloud resources, not local service deployment | Wrong tool for the job; these are for infrastructure provisioning |

**Rationale:**
- **Pure Python**: Aligns with the Python-centric assignment; no need to context-switch to YAML
- **Native idempotency**: Operations like `files.put()` and `systemd.service()` are idempotent by design
- **Lightweight**: Single `pip install pyinfra`, no daemon or master server required
- **Readable**: The `deploy.py` script reads like documentation of what will happen
- **Local testing**: `@local` target allows testing without SSH infrastructure

---

### Service Manager

**Decision:** systemd

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Supervisor** | Simple config, Python-based | External dependency, less integrated with OS, no socket activation | Not pre-installed; requires managing another service manager |
| **Docker (systemd + Docker)** | Isolation, reproducibility | Adds container layer complexity, overkill for single Python script | Unnecessary abstraction for this use case |
| **PM2** | Great for Node.js, process management | Node.js-centric, external dependency | Wrong ecosystem |
| **rc.d / init scripts** | Universal on older systems | Legacy, no auto-restart, complex script writing | systemd is the modern standard on Ubuntu 22.04 |
| **Cron with @reboot** | Simple scheduling | No restart-on-failure, no proper process management | Not a process manager; no supervision |

**Rationale:**
- **Pre-installed**: systemd is the default init system on Ubuntu 22.04
- **Production-grade features**: Built-in restart policies, logging (journald), resource limits
- **Standard practice**: Any ops engineer expects to find services in systemd
- **Integration**: Journal logs, `systemctl` commands, socket activation if needed later
- **Declarative**: The unit file is a complete specification of how the service should run

---

### Deployment Path

**Decision:** `/opt/metrics-collector/`

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| `/usr/local/bin/` | Standard for local binaries | Multi-file apps don't fit cleanly; no dedicated directory | Works for single binaries, not structured apps |
| `/home/<user>/` | User-owned, no sudo needed | Not accessible after user deletion, tied to user context | Service runs as root/system; user directories are inappropriate |
| `/var/lib/metrics-collector/` | Standard for variable data | Semantically for data, not application code | `/var/lib` is for runtime data, not executables |
| `/srv/` | Standard for site-specific data | Less commonly used, semantics vary | `/opt` is more universally understood |

**Rationale:**
- **FHS compliance**: `/opt` is the Filesystem Hierarchy Standard location for "add-on application software packages"
- **Isolation**: Dedicated directory prevents conflicts with system packages
- **Clarity**: Any ops engineer looking for a third-party service will check `/opt`
- **Clean ownership**: Easy to manage permissions, backup, or remove

---

### Logging Strategy

**Decision:** systemd journal (`StandardOutput=journal`)

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **File logging** (`/var/log/`) | Persistent, easy to grep | Requires log rotation, permissions management, separate tool | Reinventing the wheel; journald handles all this |
| **Syslog forwarding** | Centralized, standard | Requires syslog daemon configuration | Adds complexity; journald can forward to syslog if needed |
| **stdout only** | Simple | Lost on restart if not captured | Logs must persist; systemd captures stdout anyway |
| **External logging (ELK, Loki)** | Aggregation, search, dashboards | Heavy infrastructure requirement | Overkill for demo; can be added as a layer on top of journald |

**Rationale:**
- **Zero configuration**: Just setting `StandardOutput=journal` enables structured logging
- **Built-in features**: Filtering by unit (`journalctl -u metrics-collector`), time ranges, persistence
- **Forward compatibility**: journald logs can be exported to any external system later
- **Unified view**: All system logs in one place with consistent tooling

---

## Part 2: ClickHouse on Kubernetes

### Database Choice

**Decision:** ClickHouse

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **PostgreSQL + TimescaleDB** | Familiar SQL, ACID, mature ecosystem | Heavier resource usage, requires extension setup | More complex setup; ClickHouse is purpose-built for analytics |
| **InfluxDB** | Native time-series, simple setup | Custom query language (Flux), less flexible schemas | ClickHouse's SQL compatibility is more accessible |
| **Prometheus + VictoriaMetrics** | Metrics-native, excellent for monitoring | Pull-based model, requires exposition | Different paradigm; assignment requires push-based ingestion |
| **QuestDB** | Fast time-series, SQL support | Smaller community, less battle-tested | ClickHouse has stronger enterprise adoption |
| **Druid** | Real-time analytics, high availability | Complex architecture (multiple node types) | Operational overhead too high for demo |

**Rationale:**
- **Performance**: ClickHouse is designed for high-throughput analytical queries on columnar data
- **SQL compatibility**: Standard SQL lowers the learning curve
- **Simple deployment**: Single binary, works well with minimal resources
- **HTTP interface**: No special client required; `curl` can query the database
- **Assignment requirement**: Explicitly specified ClickHouse for Part 2

---

### Kubernetes Workload Type

**Decision:** StatefulSet

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Deployment** | Simple, works for stateless apps | No stable network identity, no ordered deployment | Databases need stable storage; PVC naming is unpredictable |
| **DaemonSet** | One pod per node | Wrong semantic; we want exactly N replicas, not per-node | Not applicable for database workloads |
| **Bare Pod** | Simplest possible | No restart policy, no scaling, not production-ready | Too primitive; would not survive node failures |
| **Operator (clickhouse-operator)** | Full lifecycle management, HA | Heavy dependency, complex for single-node demo | Overkill for demo; adds operational overhead |

**Rationale:**
- **Stable identity**: `clickhouse-0` is a predictable pod name, important for debugging
- **Stable storage**: `volumeClaimTemplates` create persistent volumes with predictable names
- **Ordered operations**: StatefulSets deploy/scale pods sequentially, critical for databases
- **Production pattern**: Using StatefulSet demonstrates understanding of database best practices

---

### Storage Engine

**Decision:** MergeTree

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Log** | Simpler, good for append-only | No indexing, inefficient for queries | Metrics need to be queried by job_id/time; Log is too basic |
| **TinyLog** | Minimal overhead | Single-threaded, no concurrent reads | Not suitable for any production-like scenario |
| **ReplacingMergeTree** | Deduplication by key | Adds complexity; we don't need dedup | Simple insert-and-query pattern doesn't require dedup |
| **AggregatingMergeTree** | Pre-aggregated data | Requires materialized views; overkill for raw metrics | Demo doesn't require aggregation |
| **Memory** | Fast, in-memory | Data lost on restart | Persistent storage is a requirement |

**Rationale:**
- **Standard choice**: MergeTree is ClickHouse's default recommended engine for most use cases
- **Efficient ordering**: `ORDER BY (job_id, timestamp)` enables fast filtering
- **Background merges**: Automatic optimization without manual intervention
- **Compression**: Columnar storage compresses time-series data efficiently
- **Production-ready**: Used by ClickHouse in production at massive scale

---

### Client Protocol

**Decision:** HTTP interface (port 8123)

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Native protocol (9000)** | More efficient, binary format | Requires ClickHouse client library, harder to debug | HTTP is simpler and curl-testable |
| **MySQL wire protocol (9004)** | Compatible with MySQL clients | Compatibility layer adds overhead; not all features supported | Unnecessary indirection |
| **PostgreSQL wire protocol (9005)** | Compatible with PostgreSQL clients | Same as MySQL wire; adds complexity | No benefit over native HTTP |
| **gRPC** | Typed, efficient | Requires proto definitions, heavier tooling | Not natively supported by ClickHouse |

**Rationale:**
- **Simplicity**: `curl` can execute queries, insert data, and check health
- **Debugging**: HTTP requests/responses are human-readable
- **No client library required**: Works with any HTTP client in any language
- **Load balancer friendly**: HTTP is well-understood by proxies and ingress controllers
- **Assignment-appropriate**: Demonstrates operational simplicity over micro-optimization

---

### Data Insertion Format

**Decision:** TabSeparated

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **JSONEachRow** | Human-readable, self-describing | Higher parsing overhead, larger payloads | Overhead not justified for simple row format |
| **Native** | Most efficient, binary | Requires ClickHouse client library | Adds dependency; benefits not needed at this scale |
| **CSV** | Universal | Escaping complexity, less efficient than TSV | TabSeparated is simpler and faster |
| **Parquet** | Columnar, compressed | Requires generating Parquet files; complex | Overkill for row-by-row insertion |
| **Arrow** | In-memory columnar format | Similar to Parquet; adds dependency | Not needed for this use case |

**Rationale:**
- **Efficiency**: TabSeparated has minimal parsing overhead
- **Simplicity**: Easy to generate in Python with `\t.join()` or f-strings
- **ClickHouse preference**: Recommended for bulk HTTP inserts
- **Debuggable**: Easy to inspect visually (just tabs and newlines)

---

### Service Type

**Decision:** ClusterIP

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **NodePort** | External access without LoadBalancer | Exposes on all nodes; port range limitations (30000-32767) | Security concern; ClusterIP + port-forward is safer for demo |
| **LoadBalancer** | External IP, production-like | Requires cloud provider or MetalLB; overkill for local testing | Adds infrastructure dependency |
| **Headless Service** | Direct pod DNS access | Typically used with StatefulSet for inter-pod communication | We only have one pod; standard service is sufficient |
| **Ingress** | HTTP routing, TLS termination | Requires ingress controller; adds complexity | ClickHouse HTTP interface doesn't need HTTP routing features |

**Rationale:**
- **Security**: Database should not be exposed externally by default
- **Simplicity**: `kubectl port-forward` is the standard pattern for local development
- **Flexibility**: Easy to add NodePort/LoadBalancer later if needed
- **Best practice**: Databases should be accessed through internal networking in production

---

### Deployment Method

**Decision:** Raw Kubernetes YAML

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Helm chart** | Templating, versioning, easy upgrades | Adds Helm dependency; complex for single deployment | Overkill for demo; introduces abstraction layer |
| **Kustomize** | Native k8s, overlays for environments | Requires kustomize tooling; small benefit for single manifest | Not enough variance to justify overlays |
| **Operators (clickhouse-operator)** | Full lifecycle, HA, backups | Heavy dependency, learning curve | Massive overkill; demo needs simple deployment |
| **Pulumi/Crossplane** | Infrastructure as Code | Adds programming language layer; different paradigm | YAML is more universally understood |

**Rationale:**
- **Transparency**: YAML manifests are the source of truth; anyone can read them
- **No dependencies**: Works with `kubectl` alone
- **Learning value**: Shows understanding of Kubernetes primitives
- **Portable**: YAML works on any Kubernetes cluster without additional tooling
- **Assignment scope**: Demo doesn't need the lifecycle management that operators provide

---

### Python Client Library

**Decision:** `requests` library with raw HTTP

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **clickhouse-driver** | Native protocol, efficient | Adds dependency; requires connection management | HTTP is simpler for demo; efficiency not critical |
| **clickhouse-connect** | Modern, async support | Adds dependency; more complex API | Simple `requests.post()` is sufficient |
| **httpx** | Modern, async, HTTP/2 | Adds dependency beyond requests | No benefit for simple sync HTTP calls |
| **urllib3 / urllib** | Stdlib, no dependency | Lower-level, more verbose | `requests` is near-universal and cleaner API |

**Rationale:**
- **Near-universal**: `requests` is the de facto standard for HTTP in Python
- **Simple API**: `requests.post(url, data=query)` is self-explanatory
- **Debugging**: Easy to print/log the exact HTTP requests being made
- **Alignment**: Uses the HTTP interface which we chose for the database

---

## Cross-Cutting Decisions

### Python Version & Dependencies

**Decision:** Python 3.9+ with minimal external dependencies

| Consideration | Decision | Rationale |
|---------------|----------|-----------|
| Python version | 3.9+ | Assignment specifies Ubuntu 22.04 which ships with Python 3.10; 3.9 ensures compatibility |
| Part 1 dependencies | None (stdlib only) | Demonstrates ability to work without frameworks; `http.server` is sufficient |
| Part 2 dependencies | `requests` only | Near-universal, stable, minimal footprint |
| Type hints | Yes, where appropriate | Improves readability and enables static analysis |
| Docstrings | Yes, for all public functions | Self-documenting code is easier to maintain |

---

### Project Structure

**Decision:** Separate directories per part with individual READMEs

| Alternative | Pros | Cons | Why Rejected |
|-------------|------|------|--------------|
| **Monolithic structure** | Single location for everything | Hard to navigate; parts are conceptually separate | Assignment has two distinct parts |
| **Nested modules** (`src/part1/`) | Python package structure | Overkill; these aren't importable libraries | Parts are standalone deployment artifacts |
| **Separate repositories** | Complete isolation | Harder to submit; loses unified context | Single repo is more manageable |

**Rationale:**
- **Clear separation**: Each part is self-contained and can be understood independently
- **Individual READMEs**: Part-specific documentation lives with the code
- **Root README**: Provides overview and links to parts
- **Flat structure**: No unnecessary nesting; files are immediately visible

---

### Error Handling Philosophy

**Decision:** Fail fast with helpful error messages

| Approach | Used For | Example |
|----------|----------|---------|
| **Fail fast** | Connection errors, missing dependencies | `SystemExit(1)` with error message |
| **Graceful degradation** | Not used | Demo should fail clearly if something is wrong |
| **Retry logic** | Not implemented | Would add complexity; not required for demo |
| **Exception chaining** | Yes | `raise SystemExit(1)` after catching and logging |

**Rationale:**
- **Debugging**: Clear error messages help identify issues quickly
- **No silent failures**: Demo should either work or fail obviously
- **Simplicity**: Retry logic would add complexity without clear benefit for demo

---

## Summary: Design Principles Applied

| Principle | Application |
|-----------|-------------|
| **Simplicity** | stdlib over frameworks, raw YAML over Helm, HTTP over native protocol |
| **Idempotency** | PyInfra operations, `CREATE TABLE IF NOT EXISTS` |
| **Transparency** | Readable configs, meaningful names, comprehensive logging |
| **Production patterns** | StatefulSet for DB, systemd for process management, journal for logs |
| **Minimal dependencies** | Only `requests` as external dependency; everything else is stdlib or platform |
| **Defense in depth** | Restart policies, health checks, persistent storage |

---

*This document serves as both a design record and a demonstration of engineering decision-making methodology.*

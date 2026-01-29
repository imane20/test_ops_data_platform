#!/usr/bin/env python3

"""
send_metrics.py

Generate and insert simulated job metrics into ClickHouse via HTTP.

Usage:
    python send_metrics.py              # Insert 10 rows (creates table if needed)
    python send_metrics.py --create-table  # Only create the table, no insert
    python send_metrics.py --rows 50    # Insert 50 rows
"""

import argparse
import random
import string
from datetime import datetime

import requests

CLICKHOUSE_URL = "http://localhost:8123/"
TABLE = "job_metrics"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS job_metrics (
    job_id String,
    timestamp DateTime,
    duration_sec UInt32,
    success Bool
) ENGINE = MergeTree
ORDER BY (job_id, timestamp)
"""


def execute_query(query: str) -> None:
    """Execute a ClickHouse SQL query via HTTP."""
    response = requests.post(CLICKHOUSE_URL, data=query, timeout=10)
    response.raise_for_status()


def ensure_table_exists() -> None:
    """Create the job_metrics table if it doesn't exist."""
    try:
        execute_query(CREATE_TABLE_SQL)
        print(f"Table '{TABLE}' ready.")
    except requests.exceptions.RequestException as e:
        print(f"Error creating table: {e}")
        print("Hint: Is ClickHouse running? Try: kubectl port-forward svc/clickhouse 8123:8123")
        raise SystemExit(1)


def random_job_id() -> str:
    """Generate a random job identifier."""
    return "job_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=6))


def generate_rows(n: int = 10) -> str:
    """Generate TabSeparated rows for ClickHouse HTTP insertion."""
    rows = []
    for _ in range(n):
        job_id = random_job_id()
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        duration = random.randint(1, 300)
        success = random.choice([0, 1])
        rows.append(f"{job_id}\t{timestamp}\t{duration}\t{success}")
    return "\n".join(rows)


def insert_metrics(n: int = 10) -> None:
    """Insert n random rows into job_metrics."""
    data = generate_rows(n)

    try:
        response = requests.post(
            CLICKHOUSE_URL,
            params={"query": f"INSERT INTO {TABLE} FORMAT TabSeparated"},
            data=data,
            timeout=10,
        )
        response.raise_for_status()
        print(f"Inserted {n} rows into {TABLE}.")
    except requests.exceptions.RequestException as e:
        print(f"Error inserting data: {e}")
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Generate and insert job metrics into ClickHouse."
    )
    parser.add_argument(
        "--create-table",
        action="store_true",
        help="Only create the table (no data insertion)",
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=10,
        help="Number of rows to insert (default: 10)",
    )
    args = parser.parse_args()

    # Always ensure table exists first
    ensure_table_exists()

    if args.create_table:
        print("Table creation complete. No data inserted.")
        return

    insert_metrics(args.rows)


if __name__ == "__main__":
    main()

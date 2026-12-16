#!/usr/bin/env python3
"""Verify KRYPTOMAN's server-side Supabase PostgreSQL connection.

Requires psycopg 3 and KRYPTOMAN_SUPABASE_DB_URL. This utility is read-only: it does
not create, alter, insert, update, or delete database objects or records.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from supabase_connection import connect as connect_supabase

try:
    import psycopg
except ImportError:
    print("ERROR: psycopg 3 is missing. Install with: pip install 'psycopg[binary]>=3.2,<4'")
    raise SystemExit(2)


def _load_local_env_file() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if key and key.replace("_", "A").isalnum() and key not in os.environ:
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            os.environ[key] = value


_load_local_env_file()

REQUIRED_COLUMNS = {
    "knowledge_memory": {
        "category", "title", "content", "source_url", "source_name",
        "confidence", "metadata", "collected_at",
    },
    "market_observations": {"symbol", "timeframe", "price", "observation"},
}


def main() -> int:
    database_url = (os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or "").strip()
    if not database_url:
        print("ERROR: KRYPTOMAN_SUPABASE_DB_URL is not set in this server environment.")
        return 2

    try:
        with connect_supabase(database_url, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                if cur.fetchone() != (1,):
                    raise RuntimeError("Database ping returned an unexpected result")

                cur.execute(
                    """SELECT table_name, column_name
                       FROM information_schema.columns
                       WHERE table_schema = 'public'
                         AND table_name = ANY(%s)""",
                    (list(REQUIRED_COLUMNS),),
                )
                actual: dict[str, set[str]] = {name: set() for name in REQUIRED_COLUMNS}
                for table_name, column_name in cur.fetchall():
                    actual[table_name].add(column_name)

                missing = {
                    table: sorted(required - actual[table])
                    for table, required in REQUIRED_COLUMNS.items()
                    if required - actual[table]
                }
                absent_tables = [table for table, cols in actual.items() if not cols]

                if missing:
                    print("ERROR: Supabase is reachable, but the memory schema is incomplete.")
                    for table, columns in missing.items():
                        print(f"  public.{table}: missing columns: {', '.join(columns)}")
                    return 1

                # SELECT LIMIT 0 verifies table-level read access without reading user data.
                cur.execute("SELECT category,title,content,source_url,source_name,confidence,metadata,collected_at FROM public.knowledge_memory LIMIT 0")
                cur.execute("SELECT symbol,timeframe,price,observation FROM public.market_observations LIMIT 0")

        print("OK: Supabase PostgreSQL connection established.")
        print("OK: public.knowledge_memory has all columns required by memory.py.")
        print("OK: public.market_observations has all columns required by memory.py.")
        print("OK: read permissions verified; no data was changed.")
        return 0
    except Exception as exc:
        # Do not print the connection URL or credentials.
        print(f"ERROR: Supabase verification failed: {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

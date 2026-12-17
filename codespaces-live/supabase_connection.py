"""IPv4-aware PostgreSQL connection helper for KRYPTOMAN Supabase.

Keeps the URI hostname for TLS/SNI while preferring an IPv4 socket address when
one is available. This avoids IPv6-only routing failures on IPv4-only runners.
"""
from __future__ import annotations

import socket
from typing import Any

import psycopg
from psycopg.conninfo import conninfo_to_dict


def connect(database_url: str, *, connect_timeout: int = 10) -> Any:
    params = conninfo_to_dict(database_url)
    host = params.get("host")
    port = int(params.get("port") or 5432)
    if host:
        try:
            addresses = socket.getaddrinfo(
                host, port, family=socket.AF_INET, type=socket.SOCK_STREAM
            )
        except OSError:
            addresses = []
        if addresses:
            ipv4_address = addresses[0][4][0]
            return psycopg.connect(
                database_url, hostaddr=ipv4_address, connect_timeout=connect_timeout
            )
    return psycopg.connect(database_url, connect_timeout=connect_timeout)

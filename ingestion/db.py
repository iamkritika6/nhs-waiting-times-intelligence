"""Open a PostgreSQL connection using the same .env values Docker Compose uses."""

from __future__ import annotations

import os
from collections.abc import Mapping

import psycopg2
from dotenv import load_dotenv

REQUIRED = ("POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD")


def connection_params(env: Mapping[str, str]) -> dict[str, str]:
    missing = [name for name in REQUIRED if not env.get(name)]
    if missing:
        raise RuntimeError(f"Missing settings in .env: {', '.join(missing)}")
    return {
        "host": env["POSTGRES_HOST"],
        "port": env["POSTGRES_PORT"],
        "dbname": env["POSTGRES_DB"],
        "user": env["POSTGRES_USER"],
        "password": env["POSTGRES_PASSWORD"],
    }


def connect():
    load_dotenv()  # reads .env from the project folder; real env vars win
    return psycopg2.connect(**connection_params(os.environ), connect_timeout=5)

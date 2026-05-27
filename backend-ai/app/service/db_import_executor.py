from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Sequence


class DatabaseImportConfigurationError(RuntimeError):
    pass


class DatabaseImportExecutionError(RuntimeError):
    pass


@dataclass
class DatabaseImportResult:
    executed: bool
    database_url_present: bool
    driver_available: bool
    rows: int
    scenic_area_id: str | None = None
    document_id: str | None = None


def execute_write(
    sql: str,
    params: Sequence[Any] | None = None,
) -> None:
    _execute_write_internal(sql, params=params, fetch=None)


def execute_write_fetch_one(
    sql: str,
    params: Sequence[Any] | None = None,
) -> dict[str, Any] | None:
    return _execute_write_internal(sql, params=params, fetch="one")


def fetch_all_rows(sql: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
    connection = _connect_for_query()
    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, params or ())
                rows = cursor.fetchall()
    except Exception as exc:  # pragma: no cover - depends on runtime env
        raise DatabaseImportExecutionError(f"Failed to query database: {exc}") from exc

    return [dict(row) for row in rows]


def fetch_one_row(sql: str, params: Sequence[Any] | None = None) -> dict[str, Any] | None:
    rows = fetch_all_rows(sql, params=params)
    if not rows:
        return None
    return rows[0]


def execute_sql_import(
    sql: str,
    *,
    rows: int,
    scenic_area_id: str | None = None,
    document_id: str | None = None,
) -> DatabaseImportResult:
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise DatabaseImportConfigurationError(
            "DATABASE_URL is not configured. Set backend-ai/.env or runtime environment before executing imports."
        )

    psycopg = _load_psycopg()

    try:
        with psycopg.connect(database_url, autocommit=False) as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql)
            connection.commit()
    except Exception as exc:  # pragma: no cover - depends on runtime env
        raise DatabaseImportExecutionError(f"Failed to execute structured spot import: {exc}") from exc

    return DatabaseImportResult(
        executed=True,
        database_url_present=True,
        driver_available=True,
        rows=rows,
        scenic_area_id=scenic_area_id,
        document_id=document_id,
    )


def _connect_for_query():
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise DatabaseImportConfigurationError(
            "DATABASE_URL is not configured. Set backend-ai/.env or runtime environment before querying import results."
        )

    psycopg = _load_psycopg()

    try:
        from psycopg.rows import dict_row  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on runtime env
        raise DatabaseImportConfigurationError(
            "psycopg dict_row support is unavailable. Reinstall psycopg[binary] before querying import results."
        ) from exc

    try:
        return psycopg.connect(database_url, autocommit=True, row_factory=dict_row)
    except Exception as exc:  # pragma: no cover - depends on runtime env
        raise DatabaseImportExecutionError(f"Failed to connect to database: {exc}") from exc


def _load_psycopg():
    try:
        import psycopg  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on runtime env
        raise DatabaseImportConfigurationError(
            "psycopg is not installed. Add psycopg[binary] to the backend environment before executing imports."
        ) from exc
    return psycopg


def _execute_write_internal(
    sql: str,
    params: Sequence[Any] | None = None,
    *,
    fetch: str | None,
) -> dict[str, Any] | None:
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise DatabaseImportConfigurationError(
            "DATABASE_URL is not configured. Set backend-ai/.env or runtime environment before executing database writes."
        )

    psycopg = _load_psycopg()
    try:
        from psycopg.rows import dict_row  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on runtime env
        raise DatabaseImportConfigurationError(
            "psycopg dict_row support is unavailable. Reinstall psycopg[binary] before executing database writes."
        ) from exc

    try:
        with psycopg.connect(database_url, autocommit=False, row_factory=dict_row) as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, params or ())
                row = cursor.fetchone() if fetch == "one" else None
            connection.commit()
    except Exception as exc:  # pragma: no cover - depends on runtime env
        raise DatabaseImportExecutionError(f"Failed to execute database write: {exc}") from exc

    if row is None:
        return None
    return dict(row)

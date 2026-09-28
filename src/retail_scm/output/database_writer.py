"""Optional PostgreSQL result writer."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


class DatabaseWriter:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def write(self, table: str, rows: Iterable[Mapping[str, Any]]) -> int:
        data = list(rows)
        if not data:
            return 0
        if not table.replace("_", "").isalnum():
            raise ValueError("Unsafe table name")
        try:
            import psycopg  # type: ignore
            from psycopg import sql  # type: ignore
        except ImportError as exc:
            raise RuntimeError("psycopg is required for database output") from exc
        columns = list(data[0])
        statement = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
            sql.Identifier(table),
            sql.SQL(", ").join(map(sql.Identifier, columns)),
            sql.SQL(", ").join(sql.Placeholder() for _ in columns),
        )
        with psycopg.connect(self.dsn) as connection:
            with connection.cursor() as cursor:
                cursor.executemany(statement, [[row.get(column) for column in columns] for row in data])
        return len(data)

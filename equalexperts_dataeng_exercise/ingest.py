from __future__ import annotations

import sys
from pathlib import Path

import duckdb

DB_PATH = "warehouse.db"
SCHEMA_NAME = "blog_analysis"
TABLE_NAME = "votes"
COLUMN_NAMES = ("Id", "PostId", "VoteTypeId", "CreationDate")


def table_exists(conn: duckdb.DuckDBPyConnection) -> bool:
    result = conn.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [SCHEMA_NAME, TABLE_NAME],
    ).fetchone()
    return bool(result and result[0])


def current_columns(conn: duckdb.DuckDBPyConnection) -> list[str]:
    return [
        row[0]
        for row in conn.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = ? AND table_name = ?
            ORDER BY ordinal_position
            """,
            [SCHEMA_NAME, TABLE_NAME],
        ).fetchall()
    ]


def create_votes_table(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute(
        f"""
        CREATE TABLE {SCHEMA_NAME}.{TABLE_NAME} (
            Id BIGINT PRIMARY KEY,
            PostId BIGINT NOT NULL,
            VoteTypeId INTEGER NOT NULL,
            CreationDate TIMESTAMP NOT NULL
        )
        """
    )


def normalize_votes_table(conn: duckdb.DuckDBPyConnection) -> None:
    if not table_exists(conn):
        create_votes_table(conn)
        return

    if current_columns(conn) == list(COLUMN_NAMES):
        return

    conn.execute(
        f"""
        CREATE OR REPLACE TABLE {SCHEMA_NAME}.{TABLE_NAME} AS
        SELECT DISTINCT
            CAST(Id AS BIGINT) AS Id,
            CAST(PostId AS BIGINT) AS PostId,
            CAST(VoteTypeId AS INTEGER) AS VoteTypeId,
            CAST(CreationDate AS TIMESTAMP) AS CreationDate
        FROM {SCHEMA_NAME}.{TABLE_NAME}
        """
    )


def ingest_data(data_file: str | Path, db_path: str = DB_PATH) -> int:
    source_path = Path(data_file)
    conn = duckdb.connect(db_path)

    try:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME}")
        normalize_votes_table(conn)
        conn.execute(
            f"""
            INSERT INTO {SCHEMA_NAME}.{TABLE_NAME} (Id, PostId, VoteTypeId, CreationDate)
            WITH staged_votes AS (
                SELECT
                    CAST(Id AS BIGINT) AS Id,
                    CAST(PostId AS BIGINT) AS PostId,
                    CAST(VoteTypeId AS INTEGER) AS VoteTypeId,
                    CAST(CreationDate AS TIMESTAMP) AS CreationDate,
                    ROW_NUMBER() OVER (
                        PARTITION BY CAST(Id AS BIGINT)
                        ORDER BY CAST(CreationDate AS TIMESTAMP)
                    ) AS row_num
                FROM read_json(
                    ?,
                    format = 'newline_delimited',
                    columns = {{
                        Id: 'VARCHAR',
                        PostId: 'VARCHAR',
                        VoteTypeId: 'VARCHAR',
                        CreationDate: 'VARCHAR'
                    }}
                )
            )
            SELECT
                staged_votes.Id,
                staged_votes.PostId,
                staged_votes.VoteTypeId,
                staged_votes.CreationDate
            FROM staged_votes
            WHERE staged_votes.row_num = 1
              AND NOT EXISTS (
                  SELECT 1
                  FROM {SCHEMA_NAME}.{TABLE_NAME} existing_votes
                  WHERE existing_votes.Id = staged_votes.Id
              )
            """,
            [str(source_path)],
        )
        return conn.execute(
            f"SELECT COUNT(*) FROM {SCHEMA_NAME}.{TABLE_NAME}"
        ).fetchone()[0]
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    args = argv or sys.argv[1:]
    if len(args) != 1:
        raise SystemExit("Usage: python -m equalexperts_dataeng_exercise.ingest <path-to-jsonl>")

    total_rows = ingest_data(args[0])
    print(f"Ingested {total_rows} unique rows into {SCHEMA_NAME}.{TABLE_NAME}")
    return total_rows


if __name__ == "__main__":
    main()

from __future__ import annotations

from pathlib import Path

import duckdb

from equalexperts_dataeng_exercise.ingest import DB_PATH, SCHEMA_NAME, TABLE_NAME

VIEW_NAME = "outlier_weeks"


def votes_table_exists(conn: duckdb.DuckDBPyConnection) -> bool:
    result = conn.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [SCHEMA_NAME, TABLE_NAME],
    ).fetchone()
    return bool(result and result[0])


def create_outlier_view(db_path: str | Path = DB_PATH) -> list[tuple[int, int, int]]:
    conn = duckdb.connect(str(db_path))

    try:
        if not votes_table_exists(conn):
            raise SystemExit(
                f"Expected {SCHEMA_NAME}.{TABLE_NAME} to exist before creating {SCHEMA_NAME}.{VIEW_NAME}"
            )

        conn.execute(
            f"""
            CREATE OR REPLACE VIEW {SCHEMA_NAME}.{VIEW_NAME} AS
            WITH weekly_votes AS (
                SELECT
                    YEAR(CreationDate) AS Year,
                    CAST(FLOOR((DAYOFYEAR(CreationDate) - 1) / 7) AS INTEGER) AS WeekNumber,
                    COUNT(*) AS VoteCount
                FROM {SCHEMA_NAME}.{TABLE_NAME}
                GROUP BY 1, 2
            ),
            weekly_average AS (
                SELECT AVG(VoteCount) AS AverageVoteCount
                FROM weekly_votes
            )
            SELECT
                weekly_votes.Year,
                weekly_votes.WeekNumber,
                weekly_votes.VoteCount
            FROM weekly_votes
            CROSS JOIN weekly_average
            WHERE ABS(1 - (weekly_votes.VoteCount / weekly_average.AverageVoteCount)) > 0.2
            ORDER BY weekly_votes.Year, weekly_votes.WeekNumber
            """
        )

        rows = conn.execute(
            f"SELECT Year, WeekNumber, VoteCount FROM {SCHEMA_NAME}.{VIEW_NAME}"
        ).fetchall()
        return [(int(year), int(week), int(count)) for year, week, count in rows]
    finally:
        conn.close()


def main() -> None:
    rows = create_outlier_view()
    print("Year | WeekNumber | VoteCount")
    for year, week_number, vote_count in rows:
        print(f"{year} | {week_number} | {vote_count}")


if __name__ == "__main__":
    main()

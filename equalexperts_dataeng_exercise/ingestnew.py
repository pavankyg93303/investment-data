from pathlib import Path

import duckdb
import sys

DB_PATH = "warehouse.db"
SCHEMA_NAME = "blog_analysis"
TABLE_NAME = "votes"

def create_votes_table(conn: duckdb.DuckDBPyConnection):
    conn.execute(
        f"""
            CREATE TABLE IF NOT EXISTS blog_analysis.votes(
            Id BIGINT PRIMARY KEY,
            PostId BIGINT NOT NULL,
            VoteTypeId INTEGER NOT NULL,
            CreationDate TIMESTAMP NOT NULL
            )
        """
    )

def insert_data(conn: duckdb.DuckDBPyConnection) -> int:
    # Pass the file path as a tuple to replace the '?'
    json_path = 'uncommitted/votes.jsonl'

    query ="""
        WITH staged_votes AS (
            SELECT
                CAST(Id AS BIGINT) AS Id,
                CAST(PostId AS BIGINT) AS PostId,
                CAST(VoteTypeId AS INTEGER) AS VoteTypeId,
                CAST(CreationDate AS TIMESTAMP) AS CreationDate,
                ROW_NUMBER() OVER (
                    PARTITION BY PostId, VoteTypeId, CreationDate
                    ORDER BY CreationDate
                ) AS row_num
            FROM read_json(                
                ?,
                format = 'newline_delimited',
                columns = {
                    Id: 'VARCHAR',
                    PostId: 'VARCHAR',
                    VoteTypeId: 'VARCHAR',
                    CreationDate: 'VARCHAR'
                }
            )
        )
        SELECT * FROM staged_votes WHERE row_num > 1 LIMIT 2
    """

    # Execute and print in one go
    duplicates = conn.execute(query, [json_path]).fetchall()
    print(duplicates)
        

def ingest_data(data_file: str | Path, db_path: str = DB_PATH) -> int:
    print(f"datafile: {data_file}")
    print(f"db_path: {db_path}")
    source_path = Path(data_file)
    conn = duckdb.connect(db_path)
    try:
        conn.execute(f"Create schema if not exists {SCHEMA_NAME}")
        create_votes_table(conn)
        insert_data(conn)
        return 1
    finally:
        conn.close()

def main(argv: list[str] | None = None) -> int:
    args = argv or sys.argv[1:]
    if len(args) != 1:
        raise SystemExit("Usage: python -m equalexperts_dataeng_exercise.ingest <path-to-jsonl>")
    
    print(f"getting rows: {args[0]}")

    total_rows = ingest_data(args[0])
    #print(f"Ingested {total_rows} unique rows into {SCHEMA_NAME}.{TABLE_NAME}")
    return total_rows


if __name__ == "__main__":
    main()


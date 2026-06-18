from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import duckdb

from equalexperts_dataeng_exercise.ingest import DB_PATH, ingest_data


SAMPLE_DATA = Path("tests/test-resources/samples-votes.jsonl")


def copy_sample_data(tmp_path: Path, name: str = "votes.jsonl") -> Path:
    destination = tmp_path / name
    shutil.copyfile(SAMPLE_DATA, destination)
    return destination


def fetch_rows(db_path: Path, sql: str):
    connection = duckdb.connect(str(db_path), read_only=True)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def test_ingest_creates_votes_table_with_expected_types(tmp_path: Path):
    data_file = copy_sample_data(tmp_path)
    db_path = tmp_path / DB_PATH

    row_count = ingest_data(data_file, str(db_path))

    assert row_count == 16
    assert fetch_rows(
        db_path,
        """
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'blog_analysis' AND table_name = 'votes'
        ORDER BY ordinal_position
        """,
    ) == [
        ("Id", "BIGINT"),
        ("PostId", "BIGINT"),
        ("VoteTypeId", "INTEGER"),
        ("CreationDate", "TIMESTAMP"),
    ]


def test_ingest_is_idempotent_when_loading_the_same_file_twice(tmp_path: Path):
    data_file = copy_sample_data(tmp_path)
    db_path = tmp_path / DB_PATH

    ingest_data(data_file, str(db_path))
    row_count = ingest_data(data_file, str(db_path))

    assert row_count == 16
    assert fetch_rows(
        db_path,
        "SELECT COUNT(*), COUNT(DISTINCT Id) FROM blog_analysis.votes",
    ) == [(16, 16)]


def test_ingest_normalizes_a_legacy_votes_table_before_loading(tmp_path: Path):
    data_file = copy_sample_data(tmp_path)
    db_path = tmp_path / DB_PATH
    connection = duckdb.connect(str(db_path))
    try:
        connection.execute("CREATE SCHEMA blog_analysis")
        connection.execute(
            """
            CREATE TABLE blog_analysis.votes AS
            SELECT
                '999' AS Id,
                '100' AS PostId,
                '2' AS VoteTypeId,
                '2022-01-01T00:00:00.000' AS CreationDate,
                2022 AS Year,
                1 AS WeekNumber
            """
        )
    finally:
        connection.close()

    row_count = ingest_data(data_file, str(db_path))

    assert row_count == 17
    assert fetch_rows(
        db_path,
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'blog_analysis' AND table_name = 'votes'
        ORDER BY ordinal_position
        """,
    ) == [("Id",), ("PostId",), ("VoteTypeId",), ("CreationDate",)]


def test_command_line_ingest_uses_provided_path(tmp_path: Path):
    data_file = copy_sample_data(tmp_path, "cli-votes.jsonl")

    result = subprocess.run(
        [sys.executable, "-m", "equalexperts_dataeng_exercise.ingest", str(data_file)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Ingested 16 unique rows" in result.stdout
    assert fetch_rows(
        tmp_path / DB_PATH,
        "SELECT MIN(Id), MAX(Id), COUNT(*) FROM blog_analysis.votes",
    ) == [(1, 17, 16)]

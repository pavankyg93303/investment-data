from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import duckdb

from equalexperts_dataeng_exercise.ingest import DB_PATH, ingest_data
from equalexperts_dataeng_exercise.outliers import create_outlier_view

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


def test_create_outlier_view_returns_expected_rows_for_sample_data(tmp_path: Path):
    data_file = copy_sample_data(tmp_path)
    db_path = tmp_path / DB_PATH
    ingest_data(data_file, str(db_path))

    rows = create_outlier_view(str(db_path))

    assert rows == [
        (2022, 0, 1),
        (2022, 1, 3),
        (2022, 2, 3),
        (2022, 5, 1),
        (2022, 6, 1),
        (2022, 8, 1),
    ]


def test_create_outlier_view_recreates_the_database_view(tmp_path: Path):
    data_file = copy_sample_data(tmp_path)
    db_path = tmp_path / DB_PATH
    ingest_data(data_file, str(db_path))

    create_outlier_view(str(db_path))

    assert fetch_rows(
        db_path,
        "SELECT Year, WeekNumber, VoteCount FROM blog_analysis.outlier_weeks",
    ) == [
        (2022, 0, 1),
        (2022, 1, 3),
        (2022, 2, 3),
        (2022, 5, 1),
        (2022, 6, 1),
        (2022, 8, 1),
    ]


def test_command_line_outliers_prints_view_contents(tmp_path: Path):
    data_file = copy_sample_data(tmp_path, "cli-votes.jsonl")
    ingest_data(data_file, str(tmp_path / DB_PATH))

    result = subprocess.run(
        [sys.executable, "-m", "equalexperts_dataeng_exercise.outliers"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Year | WeekNumber | VoteCount" in result.stdout
    assert "2022 | 0 | 1" in result.stdout
    assert "2022 | 8 | 1" in result.stdout

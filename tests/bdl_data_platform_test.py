import sqlite3
from pathlib import Path

from bdl_data_platform.bdl_file import read_bdl_file
from bdl_data_platform.medallion import (
    load_bdl_to_silver,
    refresh_gold_instrument_master,
    run_bdl_pipeline,
)


def test_validates_bdl_file_and_rejects_bad_rows(tmp_path):
    bdl_file = tmp_path / "input.psv"
    bdl_file.write_text(
        "\n".join(
            [
                "SECURITY_ID|ID_TYPE|INSTRUMENT_NAME|ASSET_CLASS|CURRENCY|COUNTRY|PRICE|NAV|IRR|AS_OF_DATE",
                "GB00BDL00001|ISIN|Global Equity Fund|fund|GBP|GB|105.25|15000000|0.082|2026-05-31",
                "BAD000000004|BAD|Broken Security|unknown|GB|GB|-12.50|not-a-number||2026-05-31",
            ]
        ),
        encoding="utf-8",
    )

    result = read_bdl_file(bdl_file)

    assert len(result.valid_records) == 1
    assert len(result.issues) == 5
    assert {issue.rule_name for issue in result.issues} == {
        "unsupported_id_type",
        "unsupported_asset_class",
        "invalid_currency",
        "nav_invalid",
        "negative_price",
    }


def test_loads_valid_bdl_records_to_silver_and_quality_events(tmp_path):
    bdl_file = _write_sample_file(tmp_path)

    with sqlite3.connect(":memory:") as connection:
        result = load_bdl_to_silver(connection, bdl_file)
        silver_count = connection.execute("select count(*) from silver_bdl_records").fetchone()[0]
        quality_count = connection.execute("select count(*) from bdl_validation_events").fetchone()[0]

    assert result == {"valid": 2, "rejected": 1, "inserted": 2}
    assert silver_count == 2
    assert quality_count == 1


def test_refreshes_gold_with_latest_instrument_record(tmp_path):
    bdl_file = _write_sample_file(tmp_path)

    with sqlite3.connect(":memory:") as connection:
        load_bdl_to_silver(connection, bdl_file)
        gold_count = refresh_gold_instrument_master(connection)
        row = connection.execute(
            """
            select security_id, instrument_name, latest_price, latest_as_of_date
            from gold_instrument_master
            where security_id = 'GB00BDL00001'
            """
        ).fetchone()

    assert gold_count == 1
    assert row == ("GB00BDL00001", "Global Equity Fund", 106.1, "2026-06-30")


def test_pipeline_loads_silver_then_gold(tmp_path):
    bdl_file = _write_sample_file(tmp_path)

    with sqlite3.connect(":memory:") as connection:
        result = run_bdl_pipeline(connection, bdl_file)
        gold_count = connection.execute("select count(*) from gold_instrument_master").fetchone()[0]

    assert result == {"valid": 2, "rejected": 1, "inserted": 2, "gold_instruments": 1}
    assert gold_count == 1


def _write_sample_file(tmp_path: Path) -> Path:
    bdl_file = tmp_path / "input.psv"
    bdl_file.write_text(
        "\n".join(
            [
                "SECURITY_ID|ID_TYPE|INSTRUMENT_NAME|ASSET_CLASS|CURRENCY|COUNTRY|PRICE|NAV|IRR|AS_OF_DATE",
                "GB00BDL00001|ISIN|Global Equity Fund|fund|GBP|GB|105.25|15000000|0.082|2026-05-31",
                "GB00BDL00001|ISIN|Global Equity Fund|fund|GBP|GB|106.10|15150000|0.085|2026-06-30",
                "BAD000000004|ISIN|Broken Security|fund|GBP|GB|not-a-number|||2026-05-31",
            ]
        ),
        encoding="utf-8",
    )
    return bdl_file

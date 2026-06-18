from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from bdl_data_platform.bdl_file import BdlRecord, ValidationIssue, read_bdl_file


def ensure_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        create table if not exists silver_bdl_records (
            security_id text not null,
            id_type text not null,
            instrument_name text not null,
            asset_class text not null,
            currency text not null,
            country text not null,
            price numeric not null,
            nav numeric,
            irr numeric,
            as_of_date text not null,
            source_file text not null,
            source_line_number integer not null,
            loaded_at_utc text not null,
            primary key (security_id, as_of_date, source_file)
        );

        create table if not exists bdl_validation_events (
            event_id integer primary key autoincrement,
            source_file text not null,
            source_line_number integer not null,
            security_id text,
            rule_name text not null,
            event_message text not null,
            created_at_utc text not null
        );

        create table if not exists gold_instrument_master (
            security_id text primary key,
            id_type text not null,
            instrument_name text not null,
            asset_class text not null,
            currency text not null,
            country text not null,
            latest_price numeric not null,
            latest_nav numeric,
            latest_irr numeric,
            latest_as_of_date text not null,
            updated_at_utc text not null
        );
        """
    )


def load_bdl_to_silver(connection: sqlite3.Connection, path: Path) -> dict[str, int]:
    ensure_schema(connection)
    result = read_bdl_file(path)
    source_file = path.name

    _insert_validation_events(connection, source_file, result.issues)
    inserted = _insert_silver_records(connection, source_file, result.valid_records)

    connection.commit()
    return {"valid": len(result.valid_records), "rejected": len(result.issues), "inserted": inserted}


def refresh_gold_instrument_master(connection: sqlite3.Connection) -> int:
    ensure_schema(connection)
    updated_at = datetime.utcnow().isoformat(timespec="seconds")

    connection.execute("delete from gold_instrument_master")
    cursor = connection.execute(
        """
        insert into gold_instrument_master (
            security_id,
            id_type,
            instrument_name,
            asset_class,
            currency,
            country,
            latest_price,
            latest_nav,
            latest_irr,
            latest_as_of_date,
            updated_at_utc
        )
        select
            security_id,
            id_type,
            instrument_name,
            asset_class,
            currency,
            country,
            price,
            nav,
            irr,
            as_of_date,
            ?
        from (
            select
                silver_bdl_records.*,
                row_number() over (
                    partition by security_id
                    order by as_of_date desc, loaded_at_utc desc, source_line_number desc
                ) as latest_rank
            from silver_bdl_records
        )
        where latest_rank = 1
        """,
        (updated_at,),
    )
    connection.commit()
    return cursor.rowcount


def run_bdl_pipeline(connection: sqlite3.Connection, path: Path) -> dict[str, int]:
    silver_result = load_bdl_to_silver(connection, path)
    gold_count = refresh_gold_instrument_master(connection)
    return {**silver_result, "gold_instruments": gold_count}


def _insert_silver_records(
    connection: sqlite3.Connection,
    source_file: str,
    records: list[BdlRecord],
) -> int:
    loaded_at = datetime.utcnow().isoformat(timespec="seconds")
    inserted = 0

    for record in records:
        cursor = connection.execute(
            """
            insert or replace into silver_bdl_records (
                security_id,
                id_type,
                instrument_name,
                asset_class,
                currency,
                country,
                price,
                nav,
                irr,
                as_of_date,
                source_file,
                source_line_number,
                loaded_at_utc
            )
            values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.security_id,
                record.id_type,
                record.instrument_name,
                record.asset_class,
                record.currency,
                record.country,
                str(record.price),
                str(record.nav) if record.nav is not None else None,
                str(record.irr) if record.irr is not None else None,
                record.as_of_date.isoformat(),
                source_file,
                record.line_number,
                loaded_at,
            ),
        )
        inserted += cursor.rowcount

    return inserted


def _insert_validation_events(
    connection: sqlite3.Connection,
    source_file: str,
    issues: list[ValidationIssue],
) -> None:
    created_at = datetime.utcnow().isoformat(timespec="seconds")
    connection.executemany(
        """
        insert into bdl_validation_events (
            source_file,
            source_line_number,
            security_id,
            rule_name,
            event_message,
            created_at_utc
        )
        values (?, ?, ?, ?, ?, ?)
        """,
        [
            (
                source_file,
                issue.line_number,
                issue.security_id,
                issue.rule_name,
                issue.message,
                created_at,
            )
            for issue in issues
        ],
    )


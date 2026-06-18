from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from investment_data_platform.api_client import InvestmentApiClient


SUPPORTED_ACTIVITY_TYPES = {
    "capital_call",
    "distribution",
    "cash_movement",
    "trade_settlement",
}


@dataclass(frozen=True)
class InvestmentActivity:
    activity_id: str
    portfolio_id: str
    activity_type: str
    effective_date: str
    currency: str
    amount: Decimal
    source_system: str


def run_portfolio_activity_ingestion(
    client: InvestmentApiClient,
    connection: sqlite3.Connection,
    portfolio_id: str,
) -> dict[str, int]:
    ensure_schema(connection)
    rows = client.fetch_activity(portfolio_id)
    inserted = 0
    rejected = 0

    for row in rows:
        try:
            activity = normalise_activity(row)
            issues = validate_activity(activity)
        except (InvalidOperation, ValueError) as error:
            activity_id = str(row.get("id", ""))
            _record_quality_event(connection, activity_id, "activity_validation", str(error))
            rejected += 1
            continue

        if issues:
            _record_quality_event(
                connection,
                activity.activity_id,
                "activity_validation",
                "; ".join(issues),
            )
            rejected += 1
            continue

        inserted += _insert_activity(connection, activity)

    connection.commit()
    return {"inserted": inserted, "rejected": rejected}


def normalise_activity(row: dict[str, Any]) -> InvestmentActivity:
    activity_id = str(row.get("id", "")).strip()
    portfolio_id = str(row.get("portfolio_id", "")).strip()
    activity_type = str(row.get("type", "")).strip().lower()
    effective_date = _normalise_date(str(row.get("effective_date", "")).strip())
    currency = str(row.get("currency", "")).strip().upper()
    amount = Decimal(str(row.get("amount", "")).strip())
    source_system = str(row.get("source_system", "api")).strip() or "api"

    return InvestmentActivity(
        activity_id=activity_id,
        portfolio_id=portfolio_id,
        activity_type=activity_type,
        effective_date=effective_date,
        currency=currency,
        amount=amount,
        source_system=source_system,
    )


def validate_activity(activity: InvestmentActivity) -> list[str]:
    issues: list[str] = []

    if not activity.activity_id:
        issues.append("Activity id is required")
    if not activity.portfolio_id:
        issues.append("Portfolio id is required")
    if activity.activity_type not in SUPPORTED_ACTIVITY_TYPES:
        issues.append(f"Unsupported activity type: {activity.activity_type}")
    if len(activity.currency) != 3 or not activity.currency.isalpha():
        issues.append("Currency must be an ISO 4217 code")
    if activity.amount == 0:
        issues.append("Amount must not be zero")

    return issues


def create_reporting_views(connection: sqlite3.Connection) -> None:
    ensure_schema(connection)
    connection.executescript(
        """
        create view if not exists portfolio_cash_summary as
        select
            portfolio_id,
            currency,
            sum(case when activity_type = 'capital_call' then amount else 0 end) as capital_calls,
            sum(case when activity_type = 'distribution' then amount else 0 end) as distributions,
            sum(amount) as net_cash_activity
        from investment_activity
        group by portfolio_id, currency;
        """
    )
    connection.commit()


def ensure_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        create table if not exists investment_activity (
            activity_id text primary key,
            portfolio_id text not null,
            activity_type text not null,
            effective_date text not null,
            currency text not null,
            amount numeric not null,
            source_system text not null,
            loaded_at_utc text not null
        );

        create table if not exists data_quality_events (
            event_id integer primary key autoincrement,
            activity_id text,
            rule_name text not null,
            event_message text not null,
            created_at_utc text not null
        );
        """
    )


def _insert_activity(connection: sqlite3.Connection, activity: InvestmentActivity) -> int:
    cursor = connection.execute(
        """
        insert or ignore into investment_activity (
            activity_id,
            portfolio_id,
            activity_type,
            effective_date,
            currency,
            amount,
            source_system,
            loaded_at_utc
        )
        values (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            activity.activity_id,
            activity.portfolio_id,
            activity.activity_type,
            activity.effective_date,
            activity.currency,
            float(activity.amount),
            activity.source_system,
            datetime.utcnow().isoformat(timespec="seconds"),
        ),
    )
    return cursor.rowcount


def _record_quality_event(
    connection: sqlite3.Connection,
    activity_id: str,
    rule_name: str,
    message: str,
) -> None:
    connection.execute(
        """
        insert into data_quality_events (
            activity_id,
            rule_name,
            event_message,
            created_at_utc
        )
        values (?, ?, ?, ?)
        """,
        (
            activity_id or None,
            rule_name,
            message,
            datetime.utcnow().isoformat(timespec="seconds"),
        ),
    )


def _normalise_date(raw_value: str) -> str:
    if not raw_value:
        raise ValueError("Effective date is required")

    value = raw_value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(value).date().isoformat()
    except ValueError:
        return datetime.strptime(raw_value[:10], "%Y-%m-%d").date().isoformat()


import sqlite3
from decimal import Decimal

from investment_data_platform.api_client import ApiConfig, InvestmentApiClient
from investment_data_platform.pipeline import (
    create_reporting_views,
    normalise_activity,
    run_portfolio_activity_ingestion,
    validate_activity,
)


def test_ingests_api_activity_into_sql_table():
    client = InvestmentApiClient(
        ApiConfig(base_url="https://api.example.test", api_key="secret"),
        transport=lambda _url, _headers: {
            "data": [
                {
                    "id": "ACT-1",
                    "portfolio_id": "PORT-1",
                    "type": "capital_call",
                    "effective_date": "2026-01-15T00:00:00Z",
                    "currency": "gbp",
                    "amount": "-100.50",
                }
            ]
        },
    )

    with sqlite3.connect(":memory:") as connection:
        result = run_portfolio_activity_ingestion(client, connection, "PORT-1")
        row = connection.execute(
            """
            select activity_id, portfolio_id, activity_type, effective_date, currency, amount
            from investment_activity
            """
        ).fetchone()

    assert result == {"inserted": 1, "rejected": 0}
    assert row == ("ACT-1", "PORT-1", "capital_call", "2026-01-15", "GBP", -100.5)


def test_ingestion_is_idempotent_by_activity_id():
    payload = {
        "data": [
            {
                "id": "ACT-1",
                "portfolio_id": "PORT-1",
                "type": "distribution",
                "effective_date": "2026-01-16T00:00:00Z",
                "currency": "GBP",
                "amount": "50",
            }
        ]
    }
    client = InvestmentApiClient(
        ApiConfig(base_url="https://api.example.test", api_key="secret"),
        transport=lambda _url, _headers: payload,
    )

    with sqlite3.connect(":memory:") as connection:
        first_result = run_portfolio_activity_ingestion(client, connection, "PORT-1")
        second_result = run_portfolio_activity_ingestion(client, connection, "PORT-1")
        row_count = connection.execute("select count(*) from investment_activity").fetchone()[0]

    assert first_result == {"inserted": 1, "rejected": 0}
    assert second_result == {"inserted": 0, "rejected": 0}
    assert row_count == 1


def test_invalid_activity_is_recorded_as_data_quality_event():
    client = InvestmentApiClient(
        ApiConfig(base_url="https://api.example.test", api_key="secret"),
        transport=lambda _url, _headers: {
            "data": [
                {
                    "id": "ACT-BAD",
                    "portfolio_id": "PORT-1",
                    "type": "unknown_event",
                    "effective_date": "2026-01-15T00:00:00Z",
                    "currency": "GB",
                    "amount": "0",
                }
            ]
        },
    )

    with sqlite3.connect(":memory:") as connection:
        result = run_portfolio_activity_ingestion(client, connection, "PORT-1")
        quality_event = connection.execute(
            "select activity_id, rule_name, event_message from data_quality_events"
        ).fetchone()

    assert result == {"inserted": 0, "rejected": 1}
    assert quality_event[0] == "ACT-BAD"
    assert quality_event[1] == "activity_validation"
    assert "Unsupported activity type" in quality_event[2]
    assert "Currency must be an ISO 4217 code" in quality_event[2]
    assert "Amount must not be zero" in quality_event[2]


def test_cash_summary_view_groups_by_portfolio_and_currency():
    client = InvestmentApiClient(
        ApiConfig(base_url="https://api.example.test", api_key="secret"),
        transport=lambda _url, _headers: {
            "data": [
                {
                    "id": "ACT-1",
                    "portfolio_id": "PORT-1",
                    "type": "capital_call",
                    "effective_date": "2026-01-15T00:00:00Z",
                    "currency": "GBP",
                    "amount": "-100",
                },
                {
                    "id": "ACT-2",
                    "portfolio_id": "PORT-1",
                    "type": "distribution",
                    "effective_date": "2026-01-16T00:00:00Z",
                    "currency": "GBP",
                    "amount": "25",
                },
            ]
        },
    )

    with sqlite3.connect(":memory:") as connection:
        run_portfolio_activity_ingestion(client, connection, "PORT-1")
        create_reporting_views(connection)
        summary = connection.execute(
            """
            select portfolio_id, currency, capital_calls, distributions, net_cash_activity
            from portfolio_cash_summary
            """
        ).fetchone()

    assert summary == ("PORT-1", "GBP", -100, 25, -75)


def test_normalise_and_validate_activity():
    activity = normalise_activity(
        {
            "id": "ACT-1",
            "portfolio_id": "PORT-1",
            "type": "cash_movement",
            "effective_date": "2026-01-15T00:00:00Z",
            "currency": "usd",
            "amount": "10.25",
        }
    )

    assert activity.currency == "USD"
    assert activity.effective_date == "2026-01-15"
    assert activity.amount == Decimal("10.25")
    assert validate_activity(activity) == []

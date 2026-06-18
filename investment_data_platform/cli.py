from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from investment_data_platform.api_client import ApiConfig, InvestmentApiClient
from investment_data_platform.pipeline import (
    create_reporting_views,
    run_portfolio_activity_ingestion,
)


def main() -> None:
    sample_response = Path("investment_data_project/data/sample_addepar_response.json")

    def local_transport(_url: str, _headers: dict[str, str]) -> dict[str, object]:
        return json.loads(sample_response.read_text(encoding="utf-8"))

    client = InvestmentApiClient(
        ApiConfig(base_url="https://api.addepar.example", api_key="local-demo"),
        transport=local_transport,
    )

    with sqlite3.connect("investment_activity.db") as connection:
        result = run_portfolio_activity_ingestion(client, connection, "PORT-001")
        create_reporting_views(connection)
        summary = connection.execute(
            """
            select portfolio_id, currency, capital_calls, distributions, net_cash_activity
            from portfolio_cash_summary
            order by portfolio_id, currency
            """
        ).fetchall()

    print(result)
    print(summary)


if __name__ == "__main__":
    main()


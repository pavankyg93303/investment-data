from __future__ import annotations

import sqlite3
from pathlib import Path

from bdl_data_platform.medallion import run_bdl_pipeline


def main() -> None:
    sample_file = Path("bdl_data_project/data/sample_bdl_file.psv")

    with sqlite3.connect("bdl_medallion.db") as connection:
        result = run_bdl_pipeline(connection, sample_file)
        instruments = connection.execute(
            """
            select
                security_id,
                instrument_name,
                asset_class,
                currency,
                latest_price,
                latest_as_of_date
            from gold_instrument_master
            order by security_id
            """
        ).fetchall()

    print(result)
    print(instruments)


if __name__ == "__main__":
    main()

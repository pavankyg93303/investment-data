from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable, Iterable


REQUIRED_COLUMNS = [
    "SECURITY_ID",
    "ID_TYPE",
    "INSTRUMENT_NAME",
    "ASSET_CLASS",
    "CURRENCY",
    "COUNTRY",
    "PRICE",
    "NAV",
    "IRR",
    "AS_OF_DATE",
]

SUPPORTED_ID_TYPES = {"ISIN", "CUSIP", "SEDOL", "TICKER"}
SUPPORTED_ASSET_CLASSES = {
    "equity",
    "fixed_income",
    "fund",
    "private_equity",
    "real_estate",
    "cash",
}


@dataclass(frozen=True)
class BdlRecord:
    line_number: int
    security_id: str
    id_type: str
    instrument_name: str
    asset_class: str
    currency: str
    country: str
    price: Decimal
    nav: Decimal | None
    irr: Decimal | None
    as_of_date: date


@dataclass(frozen=True)
class ValidationIssue:
    line_number: int
    security_id: str | None
    rule_name: str
    message: str


@dataclass(frozen=True)
class ValidationResult:
    valid_records: list[BdlRecord]
    issues: list[ValidationIssue]


def read_bdl_file(path: Path) -> ValidationResult:
    with path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="|")
        header_issues = _validate_header(reader.fieldnames or [])
        if header_issues:
            return ValidationResult(valid_records=[], issues=header_issues)

        valid_records: list[BdlRecord] = []
        issues: list[ValidationIssue] = []

        for line_number, row in enumerate(reader, start=2):
            record, row_issues = _parse_row(line_number, row)
            issues.extend(row_issues)
            if record and not row_issues:
                valid_records.append(record)

    return ValidationResult(valid_records=valid_records, issues=issues)


def _validate_header(columns: Iterable[str]) -> list[ValidationIssue]:
    present_columns = set(columns)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in present_columns]
    if not missing_columns:
        return []

    return [
        ValidationIssue(
            line_number=1,
            security_id=None,
            rule_name="missing_required_columns",
            message=f"Missing required BDL columns: {', '.join(missing_columns)}",
        )
    ]


def _parse_row(
    line_number: int,
    row: dict[str, str],
) -> tuple[BdlRecord | None, list[ValidationIssue]]:
    security_id = row.get("SECURITY_ID", "").strip()
    issues: list[ValidationIssue] = []

    def add_issue(rule_name: str, message: str) -> None:
        issues.append(
            ValidationIssue(
                line_number=line_number,
                security_id=security_id or None,
                rule_name=rule_name,
                message=message,
            )
        )

    id_type = row.get("ID_TYPE", "").strip().upper()
    instrument_name = row.get("INSTRUMENT_NAME", "").strip()
    asset_class = row.get("ASSET_CLASS", "").strip().lower()
    currency = row.get("CURRENCY", "").strip().upper()
    country = row.get("COUNTRY", "").strip().upper()

    if not security_id:
        add_issue("security_id_required", "SECURITY_ID is required")
    if id_type not in SUPPORTED_ID_TYPES:
        add_issue("unsupported_id_type", f"ID_TYPE must be one of {sorted(SUPPORTED_ID_TYPES)}")
    if not instrument_name:
        add_issue("instrument_name_required", "INSTRUMENT_NAME is required")
    if asset_class not in SUPPORTED_ASSET_CLASSES:
        add_issue(
            "unsupported_asset_class",
            f"ASSET_CLASS must be one of {sorted(SUPPORTED_ASSET_CLASSES)}",
        )
    if len(currency) != 3:
        add_issue("invalid_currency", "CURRENCY must be a three-letter ISO code")
    if len(country) != 2:
        add_issue("invalid_country", "COUNTRY must be a two-letter ISO code")

    price = _parse_decimal(row.get("PRICE", ""), "PRICE", add_issue)
    nav = _parse_optional_decimal(row.get("NAV", ""), "NAV", add_issue)
    irr = _parse_optional_decimal(row.get("IRR", ""), "IRR", add_issue)
    as_of_date = _parse_date(row.get("AS_OF_DATE", ""), add_issue)

    if price is not None and price < 0:
        add_issue("negative_price", "PRICE must be greater than or equal to zero")

    if issues or price is None or as_of_date is None:
        return None, issues

    return (
        BdlRecord(
            line_number=line_number,
            security_id=security_id,
            id_type=id_type,
            instrument_name=instrument_name,
            asset_class=asset_class,
            currency=currency,
            country=country,
            price=price,
            nav=nav,
            irr=irr,
            as_of_date=as_of_date,
        ),
        issues,
    )


def _parse_decimal(
    raw_value: str,
    field_name: str,
    add_issue: Callable[[str, str], None],
) -> Decimal | None:
    value = raw_value.strip()
    if not value:
        add_issue(f"{field_name.lower()}_required", f"{field_name} is required")
        return None

    try:
        return Decimal(value)
    except InvalidOperation:
        add_issue(f"{field_name.lower()}_invalid", f"{field_name} must be numeric")
        return None


def _parse_optional_decimal(
    raw_value: str,
    field_name: str,
    add_issue: Callable[[str, str], None],
) -> Decimal | None:
    value = raw_value.strip()
    if not value:
        return None

    try:
        return Decimal(value)
    except InvalidOperation:
        add_issue(f"{field_name.lower()}_invalid", f"{field_name} must be numeric")
        return None


def _parse_date(raw_value: str, add_issue: Callable[[str, str], None]) -> date | None:
    value = raw_value.strip()
    if not value:
        add_issue("as_of_date_required", "AS_OF_DATE is required")
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        add_issue("as_of_date_invalid", "AS_OF_DATE must use YYYY-MM-DD format")
        return None

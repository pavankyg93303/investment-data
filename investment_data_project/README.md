# Investment Data API Integration Project

This project is a practical example for a Data Engineer role working across investment data, Python, SQL, APIs, Azure Data Factory, and operational automation.

It models an Addepar-style activity API that returns portfolio events such as capital calls, distributions, cash movements, and trade settlements. The Python pipeline consumes the API response, validates the records, deduplicates them by activity id, stores them in a SQL warehouse table, and creates a reporting view for downstream consumption.

## What This Demonstrates

- API-driven ingestion from an external investment platform
- Python transformation and validation logic
- SQL tables and reporting views
- Idempotent loading using a business key
- Data quality event capture
- Azure Data Factory orchestration pattern
- Operational workflow automation for investment operations use cases

## Local Run

From the repository root:

```powershell
python -m investment_data_platform.cli
```

The demo reads [sample_addepar_response.json](data/sample_addepar_response.json), loads `investment_activity.db`, and prints the ingestion result plus the cash summary view.

## Core Flow

```text
Addepar-style API
  -> Python API client
  -> activity normalisation
  -> validation and data quality events
  -> SQL warehouse table
  -> reporting view
  -> investment operations / reporting consumers
```

## Azure Data Factory Pattern

The example ADF pipeline is in [pipeline_call_investment_api.json](adf/pipeline_call_investment_api.json).

In a production Azure implementation, the preferred pattern would be:

```text
ADF Web Activity or Azure Function
  -> call external API
  -> land raw JSON in ADLS
  -> Copy Activity / Mapping Data Flow / Databricks transforms
  -> curated SQL or lakehouse tables
  -> Power BI / operational reporting / reconciliations
```

For small control-flow responses, ADF can consume the Web Activity output directly:

```text
@activity('Call Investment Activity API').output.data
```

For larger API responses, land the response into ADLS first because Web Activity output has a payload limit and is not intended to be the main data movement mechanism.

## Data Controls

The pipeline applies these controls:

- rejects unsupported activity types
- rejects zero-value activity records
- validates three-letter currency codes
- deduplicates by `activity_id`
- records failed validation checks in `data_quality_events`

Further production controls would include source-to-target row reconciliation, freshness checks, schema drift detection, and alerting through Azure Monitor or Microsoft Teams via Logic Apps.

## How This Maps To The Role

- **Investment data concepts:** portfolio activity, capital calls, distributions, cash movements, trade settlements
- **Python:** API client, transformation, validation, and loading logic
- **SQL:** warehouse schema and reporting view
- **ADF / Azure:** orchestration template and cloud data platform pattern
- **Automation:** replaces manual operational tracking with repeatable ingestion and data quality controls
- **Governance:** creates a clear path for lineage, monitoring, rejected records, and operational resilience


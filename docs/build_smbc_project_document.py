from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUTPUT_PATH = Path("docs/SMBC_Data_Platform_Project_Details.docx")

BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
INK = RGBColor(34, 34, 34)
MUTED = RGBColor(85, 85, 85)
TABLE_FILL = "F2F4F7"
CALLOUT_FILL = "F4F6F9"


def main() -> None:
    doc = Document()
    setup_document(doc)
    add_masthead(doc)
    add_intro(doc)
    add_architecture_sections(doc)
    add_code_sections(doc)
    add_delivery_sections(doc)
    add_assumptions(doc)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT_PATH)


def setup_document(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = INK
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for name, size, color, before, after in [
        ("Heading 1", 16, BLUE, 16, 8),
        ("Heading 2", 13, BLUE, 12, 6),
        ("Heading 3", 12, DARK_BLUE, 8, 4),
    ]:
        style = styles[name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.font.bold = True
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)

    header = section.header.paragraphs[0]
    header.text = "SMBC EMEA Data Platform | Project Details"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.runs[0].font.size = Pt(9)
    header.runs[0].font.color.rgb = MUTED

    footer = section.footer.paragraphs[0]
    footer.text = "Generated project brief"
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.runs[0].font.size = Pt(9)
    footer.runs[0].font.color.rgb = MUTED


def add_masthead(doc: Document) -> None:
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(10)

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(4)
    run = title.add_run("SMBC EMEA Strategic Data Platform")
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    run.font.size = Pt(23)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 0, 0)

    subtitle = doc.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(12)
    run = subtitle.add_run("Project explanation, architecture notes, and implementation details")
    run.font.size = Pt(14)
    run.font.color.rgb = MUTED

    for label, value in [
        ("Prepared for", "Project team review"),
        ("Source material", "Attached SMBC EMEA Data Platform architecture slides"),
        ("Code scope", "Python ingestion, validation, SQL curation, and reporting demos"),
        ("Document purpose", "Explain the project concept, moving parts, controls, and runnable code"),
    ]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        label_run = p.add_run(f"{label}: ")
        label_run.bold = True
        label_run.font.color.rgb = INK
        value_run = p.add_run(value)
        value_run.font.color.rgb = INK

    rule = doc.add_paragraph()
    add_bottom_border(rule, "9BB53D", "12")
    rule.paragraph_format.space_after = Pt(12)


def add_intro(doc: Document) -> None:
    doc.add_heading("Executive Summary", level=1)
    doc.add_paragraph(
        "The project establishes a Strategic Data Platform for SMBC EMEA so that enterprise data can be ingested from systems of record, validated, conformed, governed, and delivered as reusable data products. The goal is to reduce duplicated point-to-point flows and give consumers a faster route to trusted data for reporting, analytics, regulatory submissions, and automation."
    )
    add_callout(
        doc,
        "Core idea",
        "Move from fragile system-to-system integrations to a governed lakehouse pattern: landing/raw capture, bronze conformance, silver cleansing and domain modelling, gold data products, and managed consumption through APIs, query services, reports, and sharing mechanisms.",
    )
    doc.add_heading("Why The Project Exists", level=2)
    add_bullets(
        doc,
        [
            "Current enterprise data flows are complex, duplicated, and difficult to change.",
            "Data quality, consistency, discoverability, and automation are limited across the estate.",
            "Business growth has increased pressure on operational, risk, finance, and regulatory reporting flows.",
            "The platform creates common foundations so future delivery teams can build products with less repeated plumbing.",
        ],
    )


def add_architecture_sections(doc: Document) -> None:
    doc.add_heading("Architecture Overview", level=1)
    doc.add_paragraph(
        "The target architecture is a regional EMEA Data Platform aligned with a broader federated global data-platform model. Enterprise systems and static data sources feed the platform; the platform performs ingestion, validation, conformance, enrichment, and productisation; consumption is then exposed to business users, SMEs, external users, data scientists, analysts, and technology teams."
    )

    add_table(
        doc,
        ["Area", "Role In The Platform", "Examples From The Slides"],
        [
            ["Data sources", "Systems of record and external feeds that provide raw business events and reference data.", "Loan IQ, Profile, GBR, Salesforce, FOX, OBS, client data, traded instruments, reference data, external data."],
            ["Ingestion", "Batch or event-driven movement into a controlled landing/raw area.", "JSON, CSV, XML, text, AVRO and other file/API payload formats."],
            ["Data understood", "Validated and conformed datasets that represent business concepts consistently.", "Party, transaction, instrument, position, loan, valuation, books, prices."],
            ["Use-case layer", "Curated products shaped for consumption and ownership by domains.", "Regulatory, risk, finance, and operations data marts."],
            ["Consumption", "Access routes for people, applications, models, and reporting tools.", "Interactive querying, APIs, Power BI, Tableau, Excel, Alteryx, downstream applications."],
        ],
        [1.25, 2.65, 2.60],
    )

    doc.add_heading("Lakehouse Layers", level=2)
    add_table(
        doc,
        ["Layer", "Purpose", "Validation And Retention"],
        [
            ["Landing zone / raw", "Replica of source files for landing, archiving, reprocessing, and audit. No common model is applied.", "Existence and completeness checks; retained as long as permissible for replay and audit."],
            ["Bronze", "Ingest source data into the lakehouse format and enforce the contract supplied by the publisher/source.", "Format, schema, column, row-count, and checksum validation; short operational retention, such as the 35-day period shown in the slide."],
            ["Silver", "Conform into canonical domain models and enrich with referential quality checks.", "Referential integrity, mapping checks, data completeness, and long retention for reruns, audit, and trends."],
            ["Gold", "Reshape and aggregate into use-case-specific data marts and products.", "Quality checks driven by each use case; retention follows consumption, reporting, and regulatory requirements."],
        ],
        [1.35, 3.05, 2.10],
    )

    doc.add_heading("Governance And Sharing", level=2)
    doc.add_paragraph(
        "The slides emphasise Unity Catalog-style governance and Delta Sharing-style distribution. Data should be shared as a product with an explicit contract covering semantics, schema, data quality, timeliness, lineage, and retention. Intra-region sharing can use governed objects directly; inter-region sharing can publish governed shares where data remains in the sharing system until consumed."
    )


def add_code_sections(doc: Document) -> None:
    doc.add_heading("Code Delivered In This Repository", level=1)
    doc.add_paragraph(
        "The repository now contains two runnable demonstrations that map the architecture to concrete code. They are deliberately small, but they preserve the important platform behaviours: validation before curation, idempotent loading, rejected-record visibility, and SQL views for consumption."
    )
    add_table(
        doc,
        ["Component", "Files", "What It Demonstrates"],
        [
            ["BDL medallion pipeline", "bdl_data_platform/bdl_file.py, medallion.py, cli.py", "Pipe-delimited source ingestion, business validation, silver table loading, validation events, and latest-record gold master refresh."],
            ["Investment activity pipeline", "investment_data_platform/api_client.py, pipeline.py, cli.py", "API ingestion, normalisation, data quality checks, idempotent SQL loading, and a portfolio cash-summary reporting view."],
            ["ADF orchestration sketch", "investment_data_project/adf/pipeline_call_investment_api.json", "How a cloud orchestrator can call an external API, capture counts, and branch processing for downstream ingestion."],
            ["Sample data", "bdl_data_project/data/sample_bdl_file.psv, investment_data_project/data/sample_addepar_response.json", "Local data to run demos without live upstream systems."],
        ],
        [1.40, 2.50, 2.60],
    )

    doc.add_heading("Nitty Gritty Implementation Details", level=2)
    add_bullets(
        doc,
        [
            "Validation happens before curated inserts. Bad BDL rows and bad investment activities are recorded as quality events instead of being silently discarded.",
            "The BDL silver table keeps source file, source line number, and load timestamp to preserve lineage back to the landed file.",
            "The BDL gold master is rebuilt from silver using a latest-record windowing pattern by security identifier and as-of date.",
            "The investment activity table uses activity_id as the idempotency key, so repeated ingestion does not duplicate business events.",
            "Reporting is exposed through SQL views, keeping consumption logic close to the warehouse and reducing repeated calculations in downstream tools.",
            "The API client supports dependency injection of a transport function, so tests and demos can run without external network calls.",
        ],
    )

    doc.add_heading("How To Run The Code", level=2)
    add_table(
        doc,
        ["Task", "Command", "Expected Result"],
        [
            ["Run BDL demo", "python -m bdl_data_platform.cli", "Loads sample PSV data into bdl_medallion.db and prints load counts plus the gold instrument master."],
            ["Run investment demo", "python -m investment_data_platform.cli", "Loads sample API JSON into investment_activity.db and prints the portfolio cash summary."],
            ["Run tests", "python -m pytest -q", "Executes repository tests when pytest is available in the active Python environment."],
        ],
        [1.45, 2.30, 2.75],
    )


def add_delivery_sections(doc: Document) -> None:
    doc.add_heading("Delivery And DevSecOps", level=1)
    doc.add_paragraph(
        "The delivery approach shown in the slides is phased: architecture and governance approvals, cloud engineering and environment provisioning, foundational platform implementation, ingestion framework, market-risk MVP, strategic sourcing, testing, release, and production support. DevSecOps principles are expected to be built in early so security, automation, testing, deployment, monitoring, and collaboration are part of normal delivery rather than late-stage fixes."
    )
    add_table(
        doc,
        ["Delivery Theme", "Practical Meaning"],
        [
            ["Automation", "Repeatable builds, validation, tests, deployments, and environment promotion reduce manual release risk."],
            ["Security", "Access control, secrets handling, data classification, and permissioned data sharing are designed into the SDLC."],
            ["Quality gates", "Inline validations, retrospective checks, quality-event capture, and reconciliation support BCBS239-style trust expectations."],
            ["Federated delivery", "Hub enterprise data products can be consumed by spoke domains such as risk and finance while retaining governance consistency."],
            ["Operations", "Monitoring, support ownership, metadata, lineage, and catalogue publication make the platform sustainable after go-live."],
        ],
        [1.65, 4.85],
    )


def add_assumptions(doc: Document) -> None:
    doc.add_heading("Assumptions And Future Enhancements", level=1)
    add_bullets(
        doc,
        [
            "The local implementation uses SQLite as a lightweight stand-in for warehouse/lakehouse storage; production would use Azure storage, Delta Lake, Databricks, Unity Catalog, and governed serving layers.",
            "The BDL file and investment API are representative sources used to demonstrate the pattern, not exhaustive enterprise schemas.",
            "Production data products would include formal product ownership, published schemas, SLAs, lineage, retention policy, and access-control metadata.",
            "Future enhancements should add raw/bronze persistence, richer reconciliation, schema drift handling, alerting, deployment pipelines, and catalogue publication.",
        ],
    )
    add_callout(
        doc,
        "Bottom line",
        "The code is a compact working slice of the architecture: ingest from source, validate, preserve lineage and quality events, curate trusted tables, and expose business-ready views for consumers.",
    )


def add_bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.167
        p.add_run(item)


def add_callout(doc: Document, label: str, text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.allow_autofit = False
    set_table_width(table, [6.5])
    cell = table.cell(0, 0)
    shade_cell(cell, CALLOUT_FILL)
    set_cell_margins(cell, top=120, bottom=120, start=160, end=160)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    label_run = p.add_run(f"{label}: ")
    label_run.bold = True
    label_run.font.color.rgb = DARK_BLUE
    p.add_run(text)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.allow_autofit = False
    set_table_width(table, widths)

    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        shade_cell(cell, TABLE_FILL)
        set_cell_margins(cell)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(header)
        run.bold = True
        run.font.color.rgb = INK

    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cell = cells[index]
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.10
            p.add_run(value)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def set_table_width(table, widths: list[float]) -> None:
    for row in table.rows:
        for index, width in enumerate(widths):
            row.cells[index].width = Inches(width)
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), "9360")

    grid = tbl.tblGrid
    if grid is None:
        grid = OxmlElement("w:tblGrid")
        tbl.append(grid)
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(int(width * 1440)))
        grid.append(col)

    for row in table.rows:
        for index, width in enumerate(widths):
            tc_pr = row.cells[index]._tc.get_or_add_tcPr()
            tc_w = tc_pr.tcW
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:type"), "dxa")
            tc_w.set(qn("w:w"), str(int(width * 1440)))


def set_cell_margins(cell, top=80, bottom=80, start=120, end=120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin_name, value in [("top", top), ("bottom", bottom), ("start", start), ("end", end)]:
        node = tc_mar.find(qn(f"w:{margin_name}"))
        if node is None:
            node = OxmlElement(f"w:{margin_name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def add_bottom_border(paragraph, color: str, size: str) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


if __name__ == "__main__":
    main()

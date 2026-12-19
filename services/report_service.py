
import io
import json
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


DISCLAIMER = (
    "This report was generated automatically by AI agents from a static "
    "review of the repository code. It is a decision-support aid, not a "
    "grade. Results can be wrong or incomplete, so please check the "
    "evidence. The final evaluation and grade are decided only by the "
    "instructor."
)

ACCEPTED_VERIFICATION_STATUSES = ("passed", "passed_with_adjustments")


def summarize_requirements(items: list) -> dict:
    """
    Counts requirement statuses and picks an overall label.

    Unclear is never treated as a failure: if nothing could be
    verified the label says so instead of "Not Fulfilled".
    """

    total = len(items)
    met = sum(1 for item in items if item.get("status") == "Met")
    partial = sum(
        1 for item in items if item.get("status") == "Partially Met"
    )
    not_met = sum(1 for item in items if item.get("status") == "Not Met")
    unclear = total - met - partial - not_met

    if total == 0:
        label = "No Requirements Found"
    elif met == total:
        label = "Fulfilled"
    elif unclear == total:
        label = "Could Not Verify"
    elif not_met == total:
        label = "Not Fulfilled"
    elif not_met == 0 and partial == 0:
        label = "Partially Verified"
    elif met > 0 or partial > 0:
        label = "Partially Fulfilled"
    else:
        label = "Not Fulfilled"

    return {
        "total": total,
        "met": met,
        "partially_met": partial,
        "not_met": not_met,
        "unclear": unclear,
        "label": label
    }


def extract_snippet(
    repository_data: dict,
    evidence: dict,
    max_lines: int = 15
):
    """
    Returns the cited lines with their real line numbers ("N: code"),
    or None if the evidence cannot be found. Long ranges are cut.
    """

    file_path = evidence.get("file_path")

    content = repository_data.get("source_files", {}).get(file_path)

    if content is None:
        readme = repository_data.get("readme") or {}

        if readme.get("path") == file_path:
            content = readme.get("content")

    if not content:
        return None

    try:
        start = int(evidence.get("line_start"))
        end = int(evidence.get("line_end"))
    except (TypeError, ValueError):
        return None

    lines = content.splitlines()

    if start < 1 or end < start or end > len(lines):
        return None

    shown_end = min(end, start + max_lines - 1)

    snippet = "\n".join(
        f"{number}: {lines[number - 1]}"
        for number in range(start, shown_end + 1)
    )

    if shown_end < end:
        snippet += f"\n... ({end - shown_end} more lines)"

    return snippet


def build_coverage(repository_data: dict) -> dict:
    """What the AI could and could not read."""

    return {
        "analyzed_files": sorted(
            repository_data.get("source_files", {}).keys()
        ),
        "skipped_files": repository_data.get("skipped_files", {}),
        "tree_truncated": bool(
            repository_data.get("tree_truncated", False)
        )
    }


def generate_report(review_result: dict) -> dict:
    """
    Generates a structured evaluation report
    from the completed review workflow.
    """

    verification_status = review_result.get("verification_status")

    if verification_status not in ACCEPTED_VERIFICATION_STATUSES:
        raise ValueError(
            "Cannot generate report before successful verification."
        )

    report = review_result.get("final_report")

    if not report:
        raise ValueError("Evaluation report data is missing.")

    status_counts = report.get("status_counts", {})
    total_items = sum(status_counts.values())

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": DISCLAIMER,
        "verification_status": verification_status,
        "verification_adjustments": review_result.get(
            "verification_adjustments", []
        ),
        "coverage": build_coverage(
            review_result.get("repository_data", {})
        ),
        "summary": {
            "total_items": total_items,
            "met": status_counts.get("Met", 0),
            "partially_met": status_counts.get("Partially Met", 0),
            "not_met": status_counts.get("Not Met", 0),
            "unclear": status_counts.get("Unclear", 0),
            "requirements": summarize_requirements(
                report.get("requirements_summary", [])
            )
        },
        "evaluation": report
    }


def save_report(report: dict, file_path: str = "evaluation_report.json"):
    """
    Saves the evaluation report as a JSON file.
    """

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )


def report_to_json_bytes(report: dict) -> bytes:
    """JSON export used by the download button."""

    return json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    ).encode("utf-8")


def _text(value) -> str:
    """Escape model or student text for reportlab Paragraphs."""

    return escape(str(value if value is not None else ""))


def _items_table(items: list, styles) -> Table:
    """Table with item, status and evidence; cells wrap long text."""

    body = styles["BodyText"]

    rows = [[
        Paragraph("<b>ID</b>", body),
        Paragraph("<b>Item</b>", body),
        Paragraph("<b>Status</b>", body),
        Paragraph("<b>Evidence</b>", body)
    ]]

    for item in items:

        evidence_lines = [
            (
                f"{_text(e.get('file_path'))}:"
                f"{_text(e.get('line_start'))}-{_text(e.get('line_end'))}"
            )
            for e in item.get("evidence", [])
        ]

        rows.append([
            Paragraph(_text(item.get("item_id")), body),
            Paragraph(_text(item.get("item")), body),
            Paragraph(_text(item.get("status")), body),
            Paragraph(
                "<br/>".join(evidence_lines) or "-",
                body
            )
        ])

    table = Table(rows, colWidths=[35, 220, 60, 160], repeatRows=1)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP")
    ]))

    return table


def generate_pdf_report(report: dict, file_path="evaluation_report.pdf"):
    """
    Generates a concise evaluation report for teachers.
    file_path can be a path or a file-like object (for example BytesIO).
    """

    document = SimpleDocTemplate(file_path, pagesize=A4)

    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    elements = []

    evaluation = report["evaluation"]

    elements.append(
        Paragraph("Assignment Evaluation Report", styles["Title"])
    )
    elements.append(
        Paragraph(
            f"<i>{_text(report.get('disclaimer', DISCLAIMER))}</i>",
            body
        )
    )
    elements.append(Spacer(1, 15))

    elements.append(
        Paragraph("1. Requirement Fulfillment", styles["Heading2"])
    )

    requirements = evaluation.get("requirements_summary", [])
    summary = summarize_requirements(requirements)

    elements.append(
        Paragraph(
            f"<b>Status:</b> {_text(summary['label'])} "
            f"(Met {summary['met']}, "
            f"Partially Met {summary['partially_met']}, "
            f"Not Met {summary['not_met']}, "
            f"Unclear {summary['unclear']} of {summary['total']})",
            body
        )
    )
    elements.append(Spacer(1, 8))

    if requirements:
        elements.append(_items_table(requirements, styles))

    elements.append(Spacer(1, 15))

    elements.append(Paragraph("2. Code Quality", styles["Heading2"]))

    criteria = evaluation.get("criteria_summary", [])

    if criteria:
        elements.append(_items_table(criteria, styles))
    else:
        elements.append(Paragraph("No criteria evaluated.", body))

    elements.append(Spacer(1, 15))

    for section_title, key in [
        ("3. Strengths", "strengths"),
        ("4. Weaknesses", "weaknesses"),
        ("5. Areas for Improvement", "improvement_suggestions")
    ]:
        elements.append(Paragraph(section_title, styles["Heading2"]))

        entries = evaluation.get(key, [])

        if entries:
            for entry in entries:
                elements.append(Paragraph(f"- {_text(entry)}", body))
                elements.append(Spacer(1, 5))
        else:
            elements.append(Paragraph("No items identified.", body))

        elements.append(Spacer(1, 10))

    elements.append(
        Paragraph("6. Overall Assessment", styles["Heading2"])
    )
    elements.append(
        Paragraph(
            _text(
                evaluation.get(
                    "overall_assessment",
                    "No assessment available."
                )
            ),
            body
        )
    )
    elements.append(Spacer(1, 15))

    adjustments = report.get("verification_adjustments", [])

    if adjustments:
        elements.append(
            Paragraph("Automatic Verification Notes", styles["Heading2"])
        )

        for adjustment in adjustments:
            elements.append(
                Paragraph(
                    f"- {_text(adjustment.get('item_id'))}: "
                    f"{_text(adjustment.get('detail'))}",
                    body
                )
            )

        elements.append(Spacer(1, 10))

    coverage = report.get("coverage", {})
    skipped = coverage.get("skipped_files", {})

    if skipped or coverage.get("tree_truncated"):
        elements.append(Paragraph("Coverage Notes", styles["Heading2"]))

        if coverage.get("tree_truncated"):
            elements.append(
                Paragraph(
                    "The repository tree was truncated by GitHub; "
                    "some files were not seen.",
                    body
                )
            )

        for skipped_path, info in skipped.items():
            reason = (
                info.get("reason", "skipped")
                if isinstance(info, dict) else str(info)
            )
            elements.append(
                Paragraph(
                    f"- Skipped: {_text(skipped_path)} ({_text(reason)})",
                    body
                )
            )

    document.build(elements)


def build_pdf_bytes(report: dict) -> bytes:
    """PDF export used by the download button."""

    buffer = io.BytesIO()

    generate_pdf_report(report, buffer)

    return buffer.getvalue()


import streamlit as st

from services.report_service import (
    DISCLAIMER,
    build_pdf_bytes,
    extract_snippet,
    report_to_json_bytes,
    summarize_requirements
)


STATUS_ICONS = {
    "Met": "✅",
    "Partially Met": "🟡",
    "Not Met": "❌",
    "Unclear": "❓"
}

SEVERITY_ICONS = {
    "High": "🔴",
    "Medium": "🟠",
    "Low": "⚪"
}


def _render_item(item: dict, repository_data: dict):
    """One checklist item: status, explanation and cited code."""

    status = item.get("status", "Unclear")
    icon = STATUS_ICONS.get(status, "❓")

    title = f"{icon} {item.get('item_id', '')} - {item.get('item', '')}"

    with st.expander(title):
        st.markdown(f"**Status:** {status}")
        st.write(item.get("explanation", ""))

        evidence_list = item.get("evidence", [])

        if not evidence_list:
            st.caption("No code evidence cited for this item.")

        for evidence in evidence_list:
            st.markdown(
                f"`{evidence.get('file_path')}` "
                f"lines {evidence.get('line_start')}-"
                f"{evidence.get('line_end')}: "
                f"{evidence.get('explanation', '')}"
            )

            snippet = extract_snippet(repository_data, evidence)

            if snippet:
                st.code(snippet, language=None)


def _render_list(title: str, entries: list, empty_text: str):
    st.subheader(title)

    if entries:
        for entry in entries:
            st.markdown(f"- {entry}")
    else:
        st.write(empty_text)


def render_report(report: dict, repository_data: dict):
    """Shows the full evaluation report to the instructor."""

    evaluation = report["evaluation"]

    st.divider()
    st.header("Assignment Evaluation Report")

    st.info(report.get("disclaimer", DISCLAIMER))

    # Coverage warnings: what the AI could not see
    coverage = report.get("coverage", {})

    if coverage.get("tree_truncated"):
        st.warning(
            "GitHub truncated the repository tree, so some files "
            "were not analyzed."
        )

    skipped = coverage.get("skipped_files", {})

    if skipped:
        lines = []

        for path, info in skipped.items():
            reason = (
                info.get("reason", "skipped")
                if isinstance(info, dict) else str(info)
            )
            lines.append(f"- `{path}`: {reason}")

        st.warning(
            "Some files were not analyzed, so the AI did not see them:\n"
            + "\n".join(lines)
        )

    if "analyzed_files" in coverage and not coverage["analyzed_files"]:
        st.warning("No source code files were found in this repository.")

    # 1. Requirement fulfillment
    st.subheader("1. Requirement Fulfillment")

    requirements = evaluation.get("requirements_summary", [])
    summary = summarize_requirements(requirements)

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Overall", summary["label"])
    col2.metric("Met", f"{summary['met']}/{summary['total']}")
    col3.metric("Partially Met", summary["partially_met"])
    col4.metric("Not Met", summary["not_met"])
    col5.metric("Unclear", summary["unclear"])

    for item in requirements:
        _render_item(item, repository_data)

    # 2. Code quality
    st.subheader("2. Code Quality")

    quality_text = evaluation.get("code_quality_analysis")

    if quality_text:
        st.write(quality_text)

    for item in evaluation.get("criteria_summary", []):
        _render_item(item, repository_data)

    # 3-5. Lists
    _render_list(
        "3. Strengths",
        evaluation.get("strengths", []),
        "No strengths identified."
    )
    _render_list(
        "4. Weaknesses",
        evaluation.get("weaknesses", []),
        "No weaknesses identified."
    )
    _render_list(
        "5. Areas for Improvement",
        evaluation.get("improvement_suggestions", []),
        "No improvement suggestions."
    )

    # 6. Identified issues
    issues = evaluation.get("potential_issues", [])

    if issues:
        st.subheader("6. Identified Issues")

        for issue in issues:
            icon = SEVERITY_ICONS.get(issue.get("severity"), "⚪")

            location = ""

            if issue.get("file"):
                location = f" (`{issue['file']}`"

                if issue.get("line"):
                    location += f" line {issue['line']}"

                location += ")"

            st.markdown(
                f"- {icon} **{issue.get('severity', 'Unknown')}**: "
                f"{issue.get('description', '')}{location}"
            )

    # 7. Overall assessment
    st.subheader("7. Overall Assessment")
    st.write(
        evaluation.get(
            "overall_assessment",
            "No overall assessment available."
        )
    )

    # Verification notes
    adjustments = report.get("verification_adjustments", [])

    if adjustments:
        with st.expander(
            f"Automatic verification notes ({len(adjustments)})"
        ):
            st.caption(
                "The system checked the AI's evidence against the real "
                "code and corrected the following."
            )

            for adjustment in adjustments:
                st.markdown(
                    f"- **{adjustment.get('item_id')}**: "
                    f"{adjustment.get('detail')}"
                )

    # Downloads
    st.divider()

    left, right = st.columns(2)

    left.download_button(
        "Download JSON report",
        data=report_to_json_bytes(report),
        file_name="evaluation_report.json",
        mime="application/json"
    )

    right.download_button(
        "Download PDF report",
        data=build_pdf_bytes(report),
        file_name="evaluation_report.pdf",
        mime="application/pdf"
    )


import copy

from models.schemas import ChecklistStatus


VALID_STATUSES = tuple(status.value for status in ChecklistStatus)

EVIDENCE_REQUIRED_STATUSES = ("Met", "Partially Met")


EVIDENCE_REQUIRED_FOR_MET = ("requirements_summary", "criteria_summary")


def _collect_known_files(repository_data: dict) -> dict:
    """Files whose content the model was allowed to cite."""

    known_files = dict(repository_data.get("source_files", {}))

    readme = repository_data.get("readme") or {}

    if readme.get("path") and readme.get("content"):
        known_files[readme["path"]] = readme["content"]

    return known_files


def _evidence_problem(evidence: dict, known_files: dict):
    """
    Returns a reason string if the evidence cannot be confirmed
    against the repository, otherwise None.
    """

    file_path = evidence.get("file_path")

    if not file_path or file_path not in known_files:
        return f"file '{file_path}' does not exist in the repository data"

    try:
        start = evidence.get("line_start")
        end = evidence.get("line_end")

        if isinstance(start, bool) or isinstance(end, bool):
            raise TypeError

        start = int(start)
        end = int(end)

    except (TypeError, ValueError):
        return "line numbers are missing or not integers"

    lines = known_files[file_path].splitlines()

    if start < 1 or end < start or end > len(lines):
        return (
            f"lines {start}-{end} are outside '{file_path}' "
            f"(1-{len(lines)})"
        )

    if not any(line.strip() for line in lines[start - 1:end]):
        return f"lines {start}-{end} of '{file_path}' are empty"

    return None


def verification_agent(state: dict) -> dict:
    """
    Verifies the evaluation report against the real repository content.

    - Evidence that points to a missing file or to lines that do not
      exist is removed.
    - A "Met" result without any confirmed evidence is downgraded to
      "Unclear" (never to "Not Met").
    - Invalid statuses become "Unclear".
    - Problems never crash the workflow; every change is recorded in
      verification_adjustments so the teacher can see it.
    """

    original_report = state.get("final_report", {})

    if not original_report:
        raise ValueError("Final report is missing.")

    report = copy.deepcopy(original_report)

    known_files = _collect_known_files(
        state.get("repository_data", {})
    )

    adjustments = []

    for summary_key in ("requirements_summary", "criteria_summary"):

        for item in report.get(summary_key, []):

            item_id = item.get("item_id") or "(no id)"

            if item.get("status") not in VALID_STATUSES:
                adjustments.append({
                    "item_id": item_id,
                    "type": "invalid_status",
                    "detail": (
                        f"Status '{item.get('status')}' is not valid; "
                        "set to Unclear."
                    )
                })
                item["status"] = "Unclear"

            confirmed_evidence = []

            for evidence in item.get("evidence", []):

                problem = _evidence_problem(evidence, known_files)

                if problem:
                    adjustments.append({
                        "item_id": item_id,
                        "type": "evidence_removed",
                        "detail": problem
                    })
                else:
                    confirmed_evidence.append(evidence)

            item["evidence"] = confirmed_evidence

            if (
                item["status"] in EVIDENCE_REQUIRED_STATUSES
                and summary_key in EVIDENCE_REQUIRED_FOR_MET
                and not confirmed_evidence
            ):
                previous_status = item["status"]

                adjustments.append({
                    "item_id": item_id,
                    "type": "downgraded_to_unclear",
                    "detail": (
                        f"Marked {previous_status}, but no evidence "
                        "could be confirmed in the repository."
                    )
                })

                item["status"] = "Unclear"
                item["explanation"] = (
                    f"{item.get('explanation', '')} "
                    f"[Verification: downgraded from {previous_status} "
                    "to Unclear because no valid code evidence was "
                    "confirmed.]"
                ).strip()

    for issue in report.get("potential_issues", []):

        file_path = issue.get("file")

        if file_path is None:
            continue

        lines = known_files.get(file_path, "").splitlines()
        line = issue.get("line")

        if file_path not in known_files:
            adjustments.append({
                "item_id": "potential_issue",
                "type": "issue_location_removed",
                "detail": (
                    f"Issue location '{file_path}' does not exist "
                    "in the repository data."
                )
            })
            issue["file"] = None
            issue["line"] = None

        elif (
            isinstance(line, bool)
            or not isinstance(line, int)
            or not 1 <= line <= len(lines)
        ):
            adjustments.append({
                "item_id": "potential_issue",
                "type": "issue_line_removed",
                "detail": (
                    f"Line {line} is not valid in '{file_path}'."
                )
            })
            issue["line"] = None

    status_counts = {status: 0 for status in VALID_STATUSES}

    for item in (
        report.get("requirements_summary", [])
        + report.get("criteria_summary", [])
    ):
        status_counts[item["status"]] += 1

    report["status_counts"] = status_counts

    return {
        "final_report": report,
        "verification_status": (
            "passed_with_adjustments" if adjustments else "passed"
        ),
        "verification_errors": [],
        "verification_adjustments": adjustments
    }


from models.schemas import ChecklistStatus

def evaluation_agent(state: dict) -> dict:
    """
    Combines code review and checklist results
    into a structured evaluation summary.
    """

    code_review = state.get("code_review", {})
    checklist_results = state.get("checklist_results", [])

    if not code_review:
        raise ValueError("Code review results are missing.")

    if not checklist_results:
        raise ValueError("Checklist results are missing.")

    status_counts = {status.value: 0 for status in ChecklistStatus}

    requirements_summary = []
    criteria_summary = []

    for result in checklist_results:

        status = result.status.value
        status_counts[status] += 1

        item_summary = {
            "item_id": result.item_id,
            "item": result.item,
            "status": status,
            "explanation": result.explanation,
            "evidence": [
                {
                    "file_path": evidence.file_path,
                    "line_start": evidence.line_start,
                    "line_end": evidence.line_end,
                    "explanation": evidence.explanation
                }
                for evidence in result.evidence
            ]
        }

        if result.category == "requirement":
            requirements_summary.append(item_summary)

        else:
            criteria_summary.append(item_summary)

    evaluation_summary = {
        "overall_assessment": code_review.get(
            "overall_assessment", ""
        ),
        "requirements_summary": requirements_summary,
        "criteria_summary": criteria_summary,
        "status_counts": status_counts,
        "code_quality_analysis": code_review.get(
            "code_quality_analysis", ""
        ),
        "potential_issues": code_review.get("potential_issues", []),
        "strengths": code_review.get("strengths", []),
        "weaknesses": code_review.get("weaknesses", []),
        "improvement_suggestions": code_review.get(
            "improvement_suggestions", []
        )
    }

    return {
        "final_report": evaluation_summary
    }

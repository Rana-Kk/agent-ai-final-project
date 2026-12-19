
from typing import TypedDict, Optional


class AssignmentReviewState(TypedDict, total=False):
    """
    Shared state used by all agents
    in the assignment review workflow.
    """

    repository_data: dict

    assignment_description: str
    criteria_description: str

    requirements: list
    evaluation_criteria: list

    code_review: dict

    checklist_results: list

    final_report: dict

    verification_status: str
    verification_errors: list
    verification_adjustments: list

    error: Optional[str]

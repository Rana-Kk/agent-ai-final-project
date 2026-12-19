
from models.schemas import (
    AssignmentRequirement,
    EvaluationCriterion,
    EvaluationChecklist
)

from services.checklist_service import evaluate_repository


def checking_agent(state: dict) -> dict:
    """
    Checks repository code against assignment requirements
    and evaluation criteria.
    """

    repository_data = state.get("repository_data", {})
    requirements_data = state.get("requirements", [])
    criteria_data = state.get("evaluation_criteria", [])

    if not repository_data:
        raise ValueError("Repository data cannot be empty.")

    requirements = [
        AssignmentRequirement(
            requirement_id=item["requirement_id"],
            description=item["description"]
        )
        for item in requirements_data
    ]

    evaluation_criteria = [
        EvaluationCriterion(
            criterion_id=item["criterion_id"],
            description=item["description"],
            weight=item.get("weight", 1.0)
        )
        for item in criteria_data
    ]

    checklist = EvaluationChecklist(
        requirements=requirements,
        evaluation_criteria=evaluation_criteria
    )

    results = evaluate_repository(
        repository_data,
        checklist
    )

    return {
        "checklist_results": results
    }

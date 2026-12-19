
from services.requirement_service import extract_requirements
from services.criteria_service import extract_evaluation_criteria


def requirement_agent(state: dict) -> dict:
    """
    Extracts assignment requirements and
    evaluation criteria for the workflow.
    """

    assignment_description = state.get("assignment_description", "")
    criteria_description = state.get("criteria_description", "")

    if not assignment_description.strip():
        raise ValueError("Assignment description cannot be empty.")

    if not criteria_description.strip():
        raise ValueError("Evaluation criteria cannot be empty.")

    requirements = extract_requirements(assignment_description)

    evaluation_criteria = extract_evaluation_criteria(
        criteria_description
    )

    return {
        "requirements": requirements,
        "evaluation_criteria": evaluation_criteria
    }

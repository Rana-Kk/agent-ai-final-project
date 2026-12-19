
from services.review_service import review_repository


def code_review_agent(state: dict) -> dict:
    """
    Reviews repository code quality
    using the existing Gemini review service.
    """

    assignment_description = state.get("assignment_description", "")
    repository_data = state.get("repository_data", {})

    if not assignment_description.strip():
        raise ValueError("Assignment description cannot be empty.")

    if not repository_data:
        raise ValueError("Repository data cannot be empty.")

    code_review = review_repository(
        assignment_description,
        repository_data
    )

    return {
        "code_review": code_review
    }

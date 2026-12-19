
from models.gemini_schemas import ReviewResponseSchema
from services.gemini_service import generate_json
from prompts.review_prompt import build_review_prompt


def review_repository(assignment_description, repository_data):
    """
    Analyzes a GitHub repository using Gemini
    and returns the result as a Python dictionary.
    """

    prompt = build_review_prompt(
        assignment_description,
        repository_data
    )

    return generate_json(
        prompt,
        response_schema=ReviewResponseSchema
    )

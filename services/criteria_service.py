

from services.gemini_service import generate_json
from prompts.criteria_prompt import build_criteria_prompt


def extract_evaluation_criteria(criteria_description: str) -> list:
    """
    Extracts evaluation criteria using Gemini
    and returns them as a Python list.
    """

    if not criteria_description or not criteria_description.strip():
        raise ValueError("Evaluation criteria cannot be empty.")

    prompt = build_criteria_prompt(criteria_description)

    parsed_response = generate_json(prompt)

    criteria = parsed_response.get("evaluation_criteria")

    if not isinstance(criteria, list):
        raise ValueError(
            "Gemini response must contain an evaluation_criteria list."
        )

    return criteria

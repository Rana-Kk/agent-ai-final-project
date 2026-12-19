

from services.gemini_service import generate_json
from prompts.requirement_prompt import build_requirement_prompt


def extract_requirements(assignment_description: str) -> list:
    """
    Extracts mandatory assignment requirements using Gemini
    and returns them as a Python list.
    """

    if not assignment_description or not assignment_description.strip():
        raise ValueError("Assignment description cannot be empty.")

    prompt = build_requirement_prompt(assignment_description)

    parsed_response = generate_json(prompt)

    requirements = parsed_response.get("requirements")

    if not isinstance(requirements, list):
        raise ValueError(
            "Gemini response must contain a requirements list."
        )

    return requirements

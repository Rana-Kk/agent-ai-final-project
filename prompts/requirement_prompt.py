
def build_requirement_prompt(assignment_description: str) -> str:
    """
    Creates a prompt that extracts mandatory assignment
    requirements from the assignment description.
    """

    return f"""
You are an assignment requirement analysis assistant.

Your task is to analyze the assignment description
and extract its mandatory functional and technical requirements.

ASSIGNMENT DESCRIPTION:
{assignment_description}

IMPORTANT RULES:

1. Extract only requirements explicitly stated or
   clearly implied by the assignment description.

2. Do not invent additional requirements.

3. Separate mandatory functionality from general
   code quality expectations.

4. Do not include criteria such as readability,
   maintainability or code organization as functional
   requirements unless explicitly required.

5. Give each requirement a unique ID:
   R1, R2, R3, etc.

6. Write each requirement as a clear and testable statement.

7. If no mandatory requirements can be identified,
   return an empty requirements list.

Return ONLY valid JSON using this structure:

{{
    "requirements": [
        {{
            "requirement_id": "R1",
            "description": "The program must support addition."
        }}
    ]
}}
"""

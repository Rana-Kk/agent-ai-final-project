
def build_criteria_prompt(evaluation_criteria: str) -> str:
    """
    Creates a prompt that extracts evaluation criteria
    from the instructor's evaluation instructions.
    """

    return f"""
You are an evaluation criteria analysis assistant.

Your task is to extract evaluation criteria from
the instructor's evaluation instructions.

INSTRUCTOR'S EVALUATION INSTRUCTIONS:
{evaluation_criteria}


IMPORTANT RULES:

1. Extract each evaluation criterion separately.
2. Do not invent additional criteria.
3. Do not confuse evaluation criteria with mandatory
   assignment functionality.
4. Give each criterion a unique ID:
   C1, C2, C3, etc.
5. Each criterion must be clear, specific, and suitable
   for evaluating software code.
6. Preserve the original meaning and scope of each criterion.
   Do not silently expand or narrow its meaning.
7. If an instructor's criterion is broad or ambiguous,
   keep its original meaning instead of inventing specific
   requirements such as input validation or exception handling.
8. Assign a default weight of 1.0 to each criterion.
9. Return an empty list if no criteria are provided.
10. Do not convert optional quality improvements into
    mandatory evaluation criteria.
Return ONLY valid JSON using this structure:

{{
    "evaluation_criteria": [
        {{
            "criterion_id": "C1",
            "description": "The code should be readable and well organized.",
            "weight": 1.0
        }}
    ]
}}
"""

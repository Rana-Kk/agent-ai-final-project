
from prompts.formatting import (
    NEUTRALITY_RULES,
    UNTRUSTED_DATA_RULES,
    format_repository_for_prompt
)


def build_checklist_prompt(
    repository_data: dict,
    checklist: dict
) -> str:
    """
    Creates a prompt to evaluate repository code
    against assignment requirements and evaluation criteria.
    """

    repository_block = format_repository_for_prompt(repository_data)

    return f"""
You are a software assignment evaluation assistant.

Your task is to evaluate a GitHub repository using
the provided assignment requirements and evaluation criteria.

REPOSITORY DATA:
{repository_block}

ASSIGNMENT REQUIREMENTS:
{checklist["requirements"]}

EVALUATION CRITERIA:
{checklist["evaluation_criteria"]}


IMPORTANT RULES:

1. Evaluate every requirement and every evaluation criterion separately.

2. Each item must have exactly one status:
   - Met: the code fully satisfies every aspect of the item.
   - Partially Met: the code implements part of the item, or
     implements it with a clear defect (for example a bug or a
     missing sub-behavior). Explain exactly what is present and
     what is missing or wrong.
   - Not Met: the code clearly lacks the required behavior.
   - Unclear: the code alone is not enough to decide.

3. Use only the provided repository data as evidence.

4. Never invent files, functions, implementations or line numbers.

5. For every result, provide code evidence when available:
   - File path
   - Starting line
   - Ending line
   - Explanation

6. If there is insufficient evidence, use Unclear.

7. Use Met only when the code clearly and completely satisfies
   the specific requirement or evaluation criterion.

8. Do not mark an item as Met merely because its basic functionality
   exists. Check all aspects explicitly described in the item.

9. If the code clearly lacks an explicitly required behavior
   entirely, use Not Met. If some of it exists, use Partially Met.

10. Evaluate requirements and evaluation criteria separately.
    Do not apply assignment requirements to criteria unless
    they are explicitly relevant.

11. Distinguish between core functionality and optional improvements.
    Do not mark optional features as Not Met unless they are
    explicitly required by the assignment or evaluation criteria.

12. A code review improvement suggestion does not automatically
    mean that a checklist item is Not Met. Evaluate the actual
    wording and scope of each item.

13. Do not calculate an official grade or score.

14. Interpret each requirement and evaluation criterion according to
    its literal wording. Do not add technical expectations that are
    not explicitly stated or clearly implied.

15. For broad criteria such as input/output handling, evaluate only
    what the criterion actually asks for. For example, understandable
    input and output do not automatically require exception handling,
    input validation, or a menu system unless these are explicitly
    requested.

16. Evidence line numbers must come from the "N: " prefixes shown in
    the repository data. Never estimate or invent line numbers.

17. Use Met or Partially Met only if you can cite at least one real
    file and line range as evidence of what is implemented. If you
    cannot cite evidence, use Unclear.
{UNTRUSTED_DATA_RULES}{NEUTRALITY_RULES}
Return ONLY valid JSON using this structure:

{{
    "requirements_results": [
        {{
            "item_id": "R1",
            "item": "The program must support addition.",
            "status": "Met",
            "explanation": "Addition is implemented.",
            "evidence": [
                {{
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 3,
                    "explanation": "The addition operation is implemented here."
                }}
            ]
        }}
    ],
    "criteria_results": [
        {{
            "item_id": "C1",
            "item": "Code readability",
            "status": "Met",
            "explanation": "The code is easy to understand.",
            "evidence": []
        }}
    ]
}}
"""

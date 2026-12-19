
from prompts.formatting import (
    NEUTRALITY_RULES,
    UNTRUSTED_DATA_RULES,
    format_repository_for_prompt
)


def build_review_prompt(assignment_description, repository_data):
    """
    Builds a prompt for analyzing a student's GitHub repository.
    """

    if not assignment_description.strip():
        raise ValueError("Assignment description cannot be empty.")

    repository_block = format_repository_for_prompt(repository_data)

    prompt = f"""
You are a software engineering code reviewer.

Analyze the student's GitHub repository based on the assignment
description provided by the instructor.

ASSIGNMENT DESCRIPTION:
{assignment_description}

REPOSITORY DATA:
{repository_block}

ANALYSIS INSTRUCTIONS:

1. Understand the assignment requirements.
2. Examine the repository structure and source code.
3. Evaluate code quality, readability and organization.
4. Identify missing functionality and potential bugs.
5. Identify strengths and weaknesses.
6. Suggest concrete improvements.

IMPORTANT RULES:

- Do not assume a feature exists without code evidence.
- Do not invent files, functions or code behavior.
- Refer to file paths and line numbers when identifying issues.
- If something cannot be verified, clearly state that.
- Do not execute repository code.
- Do not assign an official student grade.
{UNTRUSTED_DATA_RULES}{NEUTRALITY_RULES}
OUTPUT FORMAT:

Return a valid JSON object with exactly these top-level fields:

{{
  "overall_assessment": "General evaluation of the repository",
  "requirements_analysis": [
    {{
      "requirement": "Requirement name",
      "status": "Implemented, Partially Implemented, Not Implemented, or Unclear",
      "evidence": "Code evidence with file path and line numbers"
    }}
  ],
  "code_quality_analysis": "Analysis of readability, organization and maintainability",
  "potential_issues": [
    {{
      "description": "Issue description",
      "file": "File path or null",
      "line": 1,
      "severity": "Low, Medium, or High"
    }}
  ],
  "strengths": [],
  "weaknesses": [],
  "improvement_suggestions": []
}}

Return JSON only. Do not use Markdown code fences or additional explanations.
"""

    return prompt

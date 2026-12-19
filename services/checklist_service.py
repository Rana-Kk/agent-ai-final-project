
from dataclasses import asdict

from models.gemini_schemas import ChecklistResponseSchema
from services.gemini_service import generate_json
from prompts.checklist_prompt import build_checklist_prompt

from models.schemas import (
    ChecklistItemResult,
    ChecklistStatus,
    CodeEvidence
)



def parse_status(raw_status):
    """
    Converts the model's status text to a ChecklistStatus.

    Casing and underscore variants are accepted. Anything unrecognized
    becomes Unclear instead of crashing the whole analysis.
    """

    normalized = str(raw_status).strip().lower().replace("_", " ")

    for status in ChecklistStatus:
        if status.value.lower() == normalized:
            return status, ""

    return (
        ChecklistStatus.UNCLEAR,
        f" [Unrecognized status '{raw_status}' from the model; "
        "set to Unclear.]"
    )


def evaluate_repository(repository_data: dict, checklist) -> list:
    """
    Evaluates repository code against assignment requirements
    and evaluation criteria using Gemini.
    """

    checklist_data = {
        "requirements": [
            asdict(item) for item in checklist.requirements
        ],
        "evaluation_criteria": [
            asdict(item) for item in checklist.evaluation_criteria
        ]
    }

    prompt = build_checklist_prompt(
        repository_data,
        checklist_data
    )

    parsed_response = generate_json(
        prompt,
        response_schema=ChecklistResponseSchema
    )

    return parse_checklist_results(parsed_response)


def parse_checklist_results(response_data: dict):
    """
    Converts Gemini checklist evaluation results
    into Python ChecklistItemResult objects.
    """

    results = []

    result_groups = [
        ("requirement", "requirements_results"),
        ("evaluation_criterion", "criteria_results")
    ]

    for category, group_key in result_groups:

        items = response_data.get(group_key, [])

        for item in items:

            evidence_list = [
                CodeEvidence(
                    file_path=evidence["file_path"],
                    line_start=evidence["line_start"],
                    line_end=evidence["line_end"],
                    explanation=evidence["explanation"]
                )
                for evidence in item.get("evidence", [])
            ]

            status, status_note = parse_status(item.get("status"))

            result = ChecklistItemResult(
                item_id=item["item_id"],
                category=category,
                item=item["item"],
                status=status,
                explanation=f"{item['explanation']}{status_note}",
                evidence=evidence_list
            )

            results.append(result)

    return results

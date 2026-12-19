
import json

from services.checklist_service import (
    evaluate_repository,
    parse_checklist_results
)

from models.gemini_schemas import ChecklistResponseSchema
from models.schemas import (
    AssignmentRequirement,
    EvaluationCriterion,
    EvaluationChecklist,
    ChecklistStatus
)


def test_parse_checklist_results():

    response_data = {
        "requirements_results": [
            {
                "item_id": "R1",
                "item": "The program must support addition.",
                "status": "Met",
                "explanation": "Addition is implemented.",
                "evidence": [
                    {
                        "file_path": "main.py",
                        "line_start": 10,
                        "line_end": 12,
                        "explanation": "Addition is performed here."
                    }
                ]
            }
        ],
        "criteria_results": [
            {
                "item_id": "C1",
                "item": "Code readability",
                "status": "Unclear",
                "explanation": "More context is needed.",
                "evidence": []
            }
        ]
    }

    results = parse_checklist_results(response_data)

    assert len(results) == 2

    assert results[0].item_id == "R1"
    assert results[0].category == "requirement"
    assert results[0].status == ChecklistStatus.MET

    assert results[0].evidence[0].file_path == "main.py"
    assert results[0].evidence[0].line_start == 10

    assert results[1].item_id == "C1"
    assert results[1].category == "evaluation_criterion"
    assert results[1].status == ChecklistStatus.UNCLEAR


def test_evaluate_repository(monkeypatch):

    fake_response = {
        "requirements_results": [
            {
                "item_id": "R1",
                "item": "Addition",
                "status": "Met",
                "explanation": "Addition is implemented.",
                "evidence": [
                    {
                        "file_path": "main.py",
                        "line_start": 1,
                        "line_end": 3,
                        "explanation": "Addition operation."
                    }
                ]
            }
        ],
        "criteria_results": [
            {
                "item_id": "C1",
                "item": "Code readability",
                "status": "Met",
                "explanation": "The code is readable.",
                "evidence": []
            }
        ]
    }

    def mock_generate_json(prompt, response_schema=None):
        assert response_schema is ChecklistResponseSchema
        return fake_response

    monkeypatch.setattr(
        "services.checklist_service.generate_json",
        mock_generate_json
    )

    repository_data = {
        "source_code": {
            "main.py": "def add(a, b):\n    return a + b"
        }
    }

    checklist = EvaluationChecklist(
        requirements=[
            AssignmentRequirement("R1", "Addition")
        ],
        evaluation_criteria=[
            EvaluationCriterion("C1", "Code readability")
        ]
    )

    results = evaluate_repository(
        repository_data,
        checklist
    )

    assert len(results) == 2
    assert results[0].status == ChecklistStatus.MET
    assert results[1].category == "evaluation_criterion"


def test_schema_accepts_a_valid_response_including_partially_met():
    response = {
        "requirements_results": [{
            "item_id": "R1",
            "item": "Average",
            "status": "Partially Met",
            "explanation": "Formula is wrong.",
            "evidence": [{
                "file_path": "Program.cs",
                "line_start": 46,
                "line_end": 47,
                "explanation": "Average calculation."
            }]
        }],
        "criteria_results": []
    }

    parsed = ChecklistResponseSchema.model_validate(response)

    assert parsed.requirements_results[0].status == (
        ChecklistStatus.PARTIALLY_MET
    )

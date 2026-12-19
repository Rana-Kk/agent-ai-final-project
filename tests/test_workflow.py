
from workflow.graph import run_review

from models.schemas import (
    ChecklistItemResult,
    ChecklistStatus,
    CodeEvidence
)

from agents import requirement_agent as requirement_module
from agents import code_review_agent as review_module
from agents import checking_agent as checking_module


def test_full_workflow(monkeypatch):

    def mock_requirement_agent(state):
        return {
            "requirements": [
                {
                    "requirement_id": "R1",
                    "description": "Addition"
                }
            ],
            "evaluation_criteria": [
                {
                    "criterion_id": "C1",
                    "description": "Code readability",
                    "weight": 1.0
                }
            ]
        }

    def mock_code_review_agent(state):
        return {
            "code_review": {
                "overall_assessment": "The project is well structured.",
                "strengths": ["Readable code"],
                "weaknesses": [],
                "improvement_suggestions": []
            }
        }

    def mock_checking_agent(state):
        evidence = CodeEvidence(
            file_path="main.py",
            line_start=1,
            line_end=3,
            explanation="Addition is implemented."
        )

        return {
            "checklist_results": [
                ChecklistItemResult(
                    item_id="R1",
                    category="requirement",
                    item="Addition",
                    status=ChecklistStatus.MET,
                    explanation="Addition is implemented.",
                    evidence=[evidence]
                ),
                ChecklistItemResult(
                    item_id="C1",
                    category="evaluation_criterion",
                    item="Code readability",
                    status=ChecklistStatus.MET,
                    explanation="The code is readable.",
                    evidence=[evidence]
                )
            ]
        }

    monkeypatch.setattr(
        "workflow.graph.requirement_agent",
        mock_requirement_agent
    )

    monkeypatch.setattr(
        "workflow.graph.code_review_agent",
        mock_code_review_agent
    )

    monkeypatch.setattr(
        "workflow.graph.checking_agent",
        mock_checking_agent
    )

    result = run_review(
        repository_data={
            "source_files": {
                "main.py": "def add(a, b):\n    return a + b\n\nprint(add(1, 2))\n"
            }
        },
        assignment_description="Create a calculator.",
        criteria_description="Evaluate code readability."
    )

    assert result["verification_status"] == "passed"
    assert len(result["final_report"]["requirements_summary"]) == 1
    assert len(result["final_report"]["criteria_summary"]) == 1

    print("Full workflow test passed!")


if __name__ == "__main__":
    test_full_workflow()

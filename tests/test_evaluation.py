
from models.schemas import (
    AssignmentRequirement,
    EvaluationCriterion,
    EvaluationChecklist,
    ChecklistItemResult,
    ChecklistStatus,
    CodeEvidence
)


def test_evaluation_checklist():
    checklist = EvaluationChecklist(
        requirements=[
            AssignmentRequirement("R1", "Addition"),
            AssignmentRequirement("R2", "Subtraction")
        ],
        evaluation_criteria=[
            EvaluationCriterion("C1", "Code readability", 1.0),
            EvaluationCriterion("C2", "Error handling", 1.5)
        ]
    )

    assert len(checklist.requirements) == 2
    assert len(checklist.evaluation_criteria) == 2
    assert checklist.requirements[0].description == "Addition"
    assert checklist.evaluation_criteria[1].weight == 1.5


def test_checklist_item_result():
    evidence = CodeEvidence(
        file_path="main.py",
        line_start=10,
        line_end=15,
        explanation="Addition is implemented here."
    )

    result = ChecklistItemResult(
        item_id="R1",
        category="requirement",
        item="Addition",
        status=ChecklistStatus.MET,
        explanation="The requirement is implemented.",
        evidence=[evidence]
    )

    assert result.item_id == "R1"
    assert result.status == ChecklistStatus.MET
    assert result.evidence[0].file_path == "main.py"
    assert result.evidence[0].line_start == 10

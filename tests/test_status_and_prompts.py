
import json

from models.schemas import ChecklistStatus
from prompts.checklist_prompt import build_checklist_prompt
from prompts.review_prompt import build_review_prompt
from services.checklist_service import parse_status


def test_partially_met_is_a_valid_status():
    assert ChecklistStatus("Partially Met") is ChecklistStatus.PARTIALLY_MET


def test_parse_status_accepts_known_variants():
    assert parse_status("Partially Met") == (
        ChecklistStatus.PARTIALLY_MET, ""
    )
    assert parse_status("partially_met")[0] is ChecklistStatus.PARTIALLY_MET
    assert parse_status(" MET ")[0] is ChecklistStatus.MET
    assert parse_status("not met")[0] is ChecklistStatus.NOT_MET


def test_unknown_status_becomes_unclear_instead_of_crashing():
    status, note = parse_status("Partial")

    assert status is ChecklistStatus.UNCLEAR
    assert "Partial" in note


def test_checklist_prompt_defines_partially_met_and_neutrality():
    prompt = build_checklist_prompt(
        {"source_files": {"a.py": "x = 1\n"}},
        {"requirements": [], "evaluation_criteria": []}
    )

    assert "Partially Met: the code implements part" in prompt
    assert "NEUTRALITY RULES" in prompt
    assert "Never speculate about the student's intent" in prompt


def test_review_prompt_has_neutrality_rules():
    prompt = build_review_prompt(
        "Some assignment",
        {"source_files": {"a.py": "x = 1\n"}}
    )

    assert "NEUTRALITY RULES" in prompt
    assert "intentional" in prompt

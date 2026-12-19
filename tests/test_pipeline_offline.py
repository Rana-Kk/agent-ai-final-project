
"""
Runs the whole workflow with a fake Gemini, so every step
(extraction, review, checklist, verification, report) is exercised
together without network access.
"""

import json

import pytest

import services.gemini_service as gemini
from services.report_service import generate_report
from workflow.graph import run_review


REPOSITORY_DATA = {
    "repository": {"full_name": "student/calculator"},
    "source_files": {
        "Program.cs": (
            "var grades = new List<double>();\n"
            "double total = grades.Sum();\n"
            "double average = total / (grades.Count + 1);\n"
            "Console.WriteLine(average);\n"
        )
    },
    "skipped_files": {}
}

ANSWERS = {
    "assignment requirement analysis assistant": {
        "requirements": [
            {"requirement_id": "R1", "description": "Show the name."},
            {"requirement_id": "R2", "description": "Calculate average."},
            {"requirement_id": "R3", "description": "Assign a letter."}
        ]
    },
    "evaluation criteria analysis assistant": {
        "evaluation_criteria": [
            {"criterion_id": "C1", "description": "Readable.", "weight": 1.0}
        ]
    },
    "software engineering code reviewer": {
        "overall_assessment": "A short calculator with a formula bug.",
        "requirements_analysis": [],
        "code_quality_analysis": "Readable top-level code.",
        "potential_issues": [
            {
                "description": "Wrong denominator.",
                "file": "Program.cs",
                "line": 3,
                "severity": "High"
            },
            {
                "description": "Invented location.",
                "file": "Ghost.cs",
                "line": 7,
                "severity": "Low"
            }
        ],
        "strengths": ["Short"],
        "weaknesses": ["No letter grade"],
        "improvement_suggestions": ["Divide by Count"]
    },
    "software assignment evaluation assistant": {
        "requirements_results": [
            {
                "item_id": "R1", "item": "Show the name.",
                "status": "Met", "explanation": "Shown.",
                "evidence": [{
                    "file_path": "Program.cs", "line_start": 4,
                    "line_end": 4, "explanation": "Printed."
                }]
            },
            {
                "item_id": "R2", "item": "Calculate average.",
                "status": "Partially Met", "explanation": "Formula bug.",
                "evidence": [{
                    "file_path": "Program.cs", "line_start": 2,
                    "line_end": 3, "explanation": "Average computed."
                }]
            },
            {
                "item_id": "R3", "item": "Assign a letter.",
                "status": "Met", "explanation": "Claimed without proof.",
                "evidence": [{
                    "file_path": "Letters.cs", "line_start": 1,
                    "line_end": 5, "explanation": "Does not exist."
                }]
            }
        ],
        "criteria_results": [
            {
                "item_id": "C1", "item": "Readable.",
                "status": "Partial", "explanation": "Mostly.",
                "evidence": [{
                    "file_path": "Program.cs", "line_start": 1,
                    "line_end": 1, "explanation": "Clear."
                }]
            }
        ]
    }
}


@pytest.fixture
def fake_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    configs = []

    def fake_generate(api_key, prompt, config):
        configs.append(config)

        for marker, answer in ANSWERS.items():
            if marker in prompt:
                return json.dumps(answer)

        raise AssertionError("Unexpected prompt")

    monkeypatch.setattr(gemini, "_generate", fake_generate)

    return configs


def test_full_pipeline_with_fake_gemini(fake_gemini):
    result = run_review(REPOSITORY_DATA, "Some assignment", "Some criteria")

    report = generate_report(result)
    evaluation = report["evaluation"]

    statuses = {
        item["item_id"]: item["status"]
        for item in (
            evaluation["requirements_summary"]
            + evaluation["criteria_summary"]
        )
    }

    assert statuses == {
        "R1": "Met",
        "R2": "Partially Met",
        "R3": "Unclear",   # Met, but its evidence file does not exist
        "C1": "Unclear"    # unrecognized status "Partial"
    }

    assert report["verification_status"] == "passed_with_adjustments"
    assert report["summary"]["requirements"]["label"] == "Partially Fulfilled"

    # The invented issue location was removed, the real one kept.
    issues = evaluation["potential_issues"]
    assert issues[0]["file"] == "Program.cs" and issues[0]["line"] == 3
    assert issues[1]["file"] is None

    # All calls ran deterministically and asked for JSON.
    assert {config.temperature for config in fake_gemini} == {0.0}
    assert {
        config.response_mime_type for config in fake_gemini
    } == {"application/json"}


import json

import pytest

from services.report_service import generate_report, save_report


def test_generate_report():

    review_result = {
        "verification_status": "passed",
        "final_report": {
            "overall_assessment": "The project is well structured.",
            "requirements_summary": [],
            "criteria_summary": [],
            "status_counts": {
                "Met": 3,
                "Not Met": 1,
                "Unclear": 0
            },
            "strengths": ["Readable code"],
            "weaknesses": [],
            "improvement_suggestions": []
        }
    }

    report = generate_report(review_result)

    assert report["verification_status"] == "passed"
    assert "generated_at" in report
    assert report["evaluation"]["overall_assessment"] == (
        "The project is well structured."
    )


def test_generate_report_without_verification():

    review_result = {
        "verification_status": "failed",
        "final_report": {}
    }

    with pytest.raises(ValueError):
        generate_report(review_result)


def test_save_report(tmp_path):

    report = {
        "verification_status": "passed",
        "evaluation": {
            "overall_assessment": "Good project."
        }
    }

    file_path = tmp_path / "test_report.json"

    save_report(report, str(file_path))

    assert file_path.exists()

    with open(file_path, "r", encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report["verification_status"] == "passed"



def test_generate_pdf_report(tmp_path):

    from services.report_service import generate_pdf_report

    report = {
        "generated_at": "2026-12-14T10:00:00+00:00",
        "verification_status": "passed",
        "summary": {
            "total_items": 2,
            "met": 1,
            "not_met": 1,
            "unclear": 0
        },
        "evaluation": {
            "overall_assessment": "The project is well structured.",
            "requirements_summary": [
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
                            "explanation": "Addition function found."
                        }
                    ]
                }
            ],
            "criteria_summary": [
                {
                    "item_id": "C1",
                    "item": "Code readability",
                    "status": "Not Met",
                    "explanation": "Variable names need improvement.",
                    "evidence": []
                }
            ],
            "strengths": ["Simple project structure"],
            "weaknesses": ["Unclear variable names"],
            "improvement_suggestions": ["Use descriptive variable names"]
        }
    }

    file_path = tmp_path / "test_report.pdf"

    generate_pdf_report(report, str(file_path))

    assert file_path.exists()
    assert file_path.stat().st_size > 0


# ---- summarize_requirements -------------------------------------------

from services.report_service import (
    DISCLAIMER,
    build_pdf_bytes,
    extract_snippet,
    summarize_requirements
)


def _items(*statuses):
    return [{"status": status} for status in statuses]


def test_all_unclear_is_not_reported_as_failure():
    summary = summarize_requirements(_items("Unclear", "Unclear"))

    assert summary["label"] == "Could Not Verify"


def test_requirement_labels():
    assert summarize_requirements([])["label"] == "No Requirements Found"
    assert summarize_requirements(_items("Met", "Met"))["label"] == "Fulfilled"
    assert summarize_requirements(
        _items("Not Met", "Not Met")
    )["label"] == "Not Fulfilled"
    assert summarize_requirements(
        _items("Met", "Unclear")
    )["label"] == "Partially Verified"
    assert summarize_requirements(
        _items("Met", "Not Met")
    )["label"] == "Partially Fulfilled"


def test_requirement_counts():
    summary = summarize_requirements(_items("Met", "Not Met", "Unclear"))

    assert (summary["met"], summary["not_met"], summary["unclear"]) == (
        1, 1, 1
    )
    assert summary["total"] == 3


# ---- extract_snippet --------------------------------------------------

REPOSITORY = {
    "source_files": {"main.py": "a = 1\nb = 2\nc = 3\nd = 4\n"},
    "readme": {"path": "README.md", "content": "# Title\nText\n"}
}


def _evidence(path="main.py", start=2, end=3):
    return {"file_path": path, "line_start": start, "line_end": end}


def test_snippet_uses_real_line_numbers():
    assert extract_snippet(REPOSITORY, _evidence()) == "2: b = 2\n3: c = 3"


def test_snippet_from_readme():
    assert extract_snippet(
        REPOSITORY, _evidence("README.md", 1, 1)
    ) == "1: # Title"


def test_snippet_is_none_for_invalid_evidence():
    assert extract_snippet(REPOSITORY, _evidence("ghost.py")) is None
    assert extract_snippet(REPOSITORY, _evidence(start=1, end=99)) is None


def test_long_snippet_is_cut():
    repository = {"source_files": {"big.py": "x\n" * 50}}

    snippet = extract_snippet(
        repository, _evidence("big.py", 1, 40), max_lines=5
    )

    assert snippet.splitlines()[-1] == "... (35 more lines)"


# ---- report content ---------------------------------------------------

def test_generate_report_has_disclaimer_coverage_and_adjustments():
    review_result = {
        "verification_status": "passed_with_adjustments",
        "verification_adjustments": [{"item_id": "R1", "detail": "x"}],
        "repository_data": {
            "source_files": {"main.py": "a = 1\n"},
            "skipped_files": {"big.py": {"reason": "too large"}},
            "tree_truncated": True
        },
        "final_report": {
            "requirements_summary": [{"status": "Unclear"}],
            "criteria_summary": [],
            "status_counts": {"Met": 0, "Not Met": 0, "Unclear": 1}
        }
    }

    report = generate_report(review_result)

    assert report["disclaimer"] == DISCLAIMER
    assert report["verification_status"] == "passed_with_adjustments"
    assert report["coverage"]["analyzed_files"] == ["main.py"]
    assert "big.py" in report["coverage"]["skipped_files"]
    assert report["coverage"]["tree_truncated"] is True
    assert report["summary"]["requirements"]["label"] == "Could Not Verify"


def test_pdf_handles_markup_characters_and_returns_bytes():
    report = {
        "evaluation": {
            "overall_assessment": "Uses a < b & <b>tags</b> in text.",
            "requirements_summary": [{
                "item_id": "R1",
                "item": "Compare a < b",
                "status": "Met",
                "evidence": [{
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 2
                }]
            }],
            "criteria_summary": [],
            "strengths": ["Handles <edge> cases"],
            "weaknesses": [],
            "improvement_suggestions": []
        }
    }

    pdf_bytes = build_pdf_bytes(report)

    assert pdf_bytes.startswith(b"%PDF")


def test_partially_met_counts_and_labels():
    summary = summarize_requirements(_items("Met", "Partially Met"))

    assert summary["partially_met"] == 1
    assert summary["unclear"] == 0
    assert summary["label"] == "Partially Fulfilled"

    summary = summarize_requirements(
        _items("Partially Met", "Not Met", "Unclear")
    )

    assert summary["partially_met"] == 1
    assert summary["unclear"] == 1
    assert summary["label"] == "Partially Fulfilled"


def test_not_met_and_unclear_only_is_not_fulfilled():
    assert summarize_requirements(
        _items("Not Met", "Unclear")
    )["label"] == "Not Fulfilled"

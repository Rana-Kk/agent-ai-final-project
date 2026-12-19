
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def make_review_result(statuses):
    items = [
        {
            "item_id": f"R{index}",
            "item": f"Requirement {index}",
            "status": status,
            "explanation": "Because.",
            "evidence": (
                [{
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 2,
                    "explanation": "Found here."
                }]
                if status in ("Met", "Partially Met") else []
            )
        }
        for index, status in enumerate(statuses, start=1)
    ]

    counts = {"Met": 0, "Partially Met": 0, "Not Met": 0, "Unclear": 0}

    for status in statuses:
        counts[status] += 1

    return {
        "verification_status": "passed_with_adjustments",
        "verification_adjustments": [
            {"item_id": "R9", "detail": "Evidence removed."}
        ],
        "repository_data": {
            "source_files": {"main.py": "def add(a, b):\n    return a + b\n"},
            "skipped_files": {"huge.py": {"reason": "too large"}}
        },
        "final_report": {
            "overall_assessment": "Overall text.",
            "requirements_summary": items,
            "criteria_summary": [],
            "status_counts": counts,
            "code_quality_analysis": "Quality text.",
            "potential_issues": [{
                "description": "Division by zero.",
                "file": "main.py",
                "line": 2,
                "severity": "High"
            }],
            "strengths": ["Simple"],
            "weaknesses": ["No tests"],
            "improvement_suggestions": ["Add tests"]
        }
    }


def run_app(statuses):
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.session_state["review_result"] = make_review_result(statuses)
    app.run()
    return app


def test_report_renders_without_errors():
    app = run_app(["Met", "Unclear"])

    assert not app.exception
    assert not app.error

    metrics = {metric.label: metric.value for metric in app.metric}

    assert metrics["Overall"] == "Partially Verified"
    assert metrics["Met"] == "1/2"

    info_text = " ".join(info.value for info in app.info)
    assert "not a grade" in info_text

    warning_text = " ".join(w.value for w in app.warning)
    assert "huge.py" in warning_text

    code_blocks = [code.value for code in app.code]
    assert "1: def add(a, b):\n2:     return a + b" in code_blocks


def test_all_unclear_shows_could_not_verify():
    app = run_app(["Unclear", "Unclear"])

    metrics = {metric.label: metric.value for metric in app.metric}

    assert metrics["Overall"] == "Could Not Verify"


def test_partially_met_is_shown():
    app = run_app(["Met", "Partially Met", "Not Met"])

    assert not app.exception

    metrics = {metric.label: metric.value for metric in app.metric}

    assert metrics["Partially Met"] == "1"
    assert metrics["Overall"] == "Partially Fulfilled"

    expander_labels = [expander.label for expander in app.expander]
    assert any(label.startswith("🟡 R2") for label in expander_labels)

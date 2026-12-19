
from agents.verification_agent import verification_agent


REPOSITORY = {
    "source_files": {
        "main.py": "def add(a, b):\n    return a + b\n\nprint(add(1, 2))\n"
    },
    "readme": {"path": "README.md", "content": "# Calculator\nSimple.\n"}
}


def make_item(item_id, status, evidence):
    return {
        "item_id": item_id,
        "item": f"Item {item_id}",
        "status": status,
        "explanation": "Explanation.",
        "evidence": evidence
    }


def make_evidence(path="main.py", start=1, end=2):
    return {
        "file_path": path,
        "line_start": start,
        "line_end": end,
        "explanation": "Evidence."
    }


def run(requirements, criteria=None):
    return verification_agent({
        "repository_data": REPOSITORY,
        "final_report": {
            "requirements_summary": requirements,
            "criteria_summary": criteria or [],
            "status_counts": {}
        }
    })


def test_valid_evidence_passes_unchanged():
    result = run([make_item("R1", "Met", [make_evidence()])])

    assert result["verification_status"] == "passed"
    assert result["verification_adjustments"] == []
    assert result["final_report"]["status_counts"]["Met"] == 1


def test_fabricated_file_is_removed_and_met_becomes_unclear():
    result = run([make_item("R1", "Met", [make_evidence("ghost.py")])])

    item = result["final_report"]["requirements_summary"][0]

    assert item["status"] == "Unclear"
    assert item["evidence"] == []
    assert result["verification_status"] == "passed_with_adjustments"
    assert result["final_report"]["status_counts"] == {
        "Met": 0, "Partially Met": 0, "Not Met": 0, "Unclear": 1
    }


def test_out_of_range_lines_are_rejected():
    result = run([make_item("R1", "Met", [make_evidence(start=1, end=99)])])

    item = result["final_report"]["requirements_summary"][0]

    assert item["status"] == "Unclear"
    types = [a["type"] for a in result["verification_adjustments"]]
    assert "evidence_removed" in types


def test_met_without_any_evidence_is_downgraded():
    result = run([make_item("R1", "Met", [])])

    assert result["final_report"]["requirements_summary"][0][
        "status"
    ] == "Unclear"


def test_not_met_without_evidence_stays_not_met():
    result = run([make_item("R1", "Not Met", [])])

    assert result["final_report"]["requirements_summary"][0][
        "status"
    ] == "Not Met"
    assert result["verification_status"] == "passed"


def test_one_valid_evidence_keeps_met_and_drops_the_bad_one():
    result = run([
        make_item(
            "R1", "Met",
            [make_evidence(), make_evidence("ghost.py")]
        )
    ])

    item = result["final_report"]["requirements_summary"][0]

    assert item["status"] == "Met"
    assert len(item["evidence"]) == 1


def test_readme_evidence_is_accepted():
    result = run([make_item("R1", "Met", [make_evidence("README.md", 1, 2)])])

    assert result["final_report"]["requirements_summary"][0][
        "status"
    ] == "Met"


def test_invalid_status_becomes_unclear_without_crashing():
    result = run([make_item("R1", "Maybe", [])])

    assert result["final_report"]["requirements_summary"][0][
        "status"
    ] == "Unclear"


def test_input_report_is_not_mutated():
    report = {
        "requirements_summary": [make_item("R1", "Met", [])],
        "criteria_summary": [],
        "status_counts": {}
    }

    verification_agent({
        "repository_data": REPOSITORY,
        "final_report": report
    })

    assert report["requirements_summary"][0]["status"] == "Met"


def test_issue_with_unknown_file_loses_its_location():
    result = verification_agent({
        "repository_data": REPOSITORY,
        "final_report": {
            "requirements_summary": [],
            "criteria_summary": [],
            "potential_issues": [
                {"description": "Bug", "file": "ghost.py", "line": 3},
                {"description": "Real", "file": "main.py", "line": 2},
                {"description": "Bad line", "file": "main.py", "line": 99},
                {"description": "General", "file": None, "line": None}
            ]
        }
    })

    issues = result["final_report"]["potential_issues"]

    assert issues[0]["file"] is None and issues[0]["line"] is None
    assert issues[1]["file"] == "main.py" and issues[1]["line"] == 2
    assert issues[2]["file"] == "main.py" and issues[2]["line"] is None
    assert issues[3]["file"] is None
    assert result["verification_status"] == "passed_with_adjustments"


def test_partially_met_with_valid_evidence_is_kept():
    result = run([make_item("R1", "Partially Met", [make_evidence()])])

    item = result["final_report"]["requirements_summary"][0]

    assert item["status"] == "Partially Met"
    assert result["final_report"]["status_counts"]["Partially Met"] == 1
    assert result["verification_status"] == "passed"


def test_partially_met_without_evidence_is_downgraded_with_reason():
    result = run([make_item("R1", "Partially Met", [])])

    item = result["final_report"]["requirements_summary"][0]

    assert item["status"] == "Unclear"
    assert "downgraded from Partially Met" in item["explanation"]
    assert "Marked Partially Met" in result[
        "verification_adjustments"
    ][0]["detail"]

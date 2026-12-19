
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from github.errors import RepositoryNotFoundError
from tests.test_ui import make_review_result

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture(autouse=True)
def gemini_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")


def analyze(with_previous_report=False):
    app = AppTest.from_file(APP_PATH, default_timeout=30)

    if with_previous_report:
        app.session_state["review_result"] = make_review_result(["Met"])

    app.run()

    app.text_input[0].set_value("https://github.com/owner/repo")
    app.text_area[0].set_value("Some assignment")
    app.text_area[1].set_value("Some criteria")
    app.button[0].click()
    app.run()

    return app


def repository_stub(monkeypatch, source_data=None):
    monkeypatch.setattr(
        "github.repository.get_repository_data",
        lambda owner, repo: {
            "repository": {"full_name": f"{owner}/{repo}"},
            "project_structure": []
        }
    )
    monkeypatch.setattr(
        "github.file_filter.get_repository_source_files",
        lambda owner, repo, structure: source_data
    )


def test_missing_repository_shows_a_friendly_message(monkeypatch):
    def not_found(owner, repo):
        raise RepositoryNotFoundError("Repository not found. Check it.")

    monkeypatch.setattr("github.repository.get_repository_data", not_found)

    app = analyze(with_previous_report=True)

    assert not app.exception
    assert [error.value for error in app.error] == [
        "Repository not found. Check it."
    ]

    # The failed run must not leave the earlier report on screen.
    assert not [header for header in app.header]


def test_missing_gemini_key_fails_before_touching_github(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    calls = []
    monkeypatch.setattr(
        "github.repository.get_repository_data",
        lambda owner, repo: calls.append(1)
    )

    app = analyze()

    assert "GEMINI_API_KEY" in app.error[0].value
    assert calls == []


def test_repository_without_source_files_stops_before_the_ai(monkeypatch):
    repository_stub(
        monkeypatch,
        {"source_files": {}, "skipped_files": {}}
    )

    ai_calls = []
    monkeypatch.setattr(
        "workflow.graph.run_review",
        lambda *args: ai_calls.append(1)
    )

    app = analyze()

    assert "No supported source code files" in app.error[0].value
    assert ai_calls == []


def test_unexpected_error_shows_technical_details(monkeypatch):
    repository_stub(
        monkeypatch,
        {"source_files": {"a.py": "x = 1\n"}, "skipped_files": {}}
    )

    def explode(*args):
        raise RuntimeError("boom")

    monkeypatch.setattr("workflow.graph.run_review", explode)

    app = analyze()

    assert "unexpected error" in app.error[0].value
    assert any(
        expander.label == "Technical details" for expander in app.expander
    )
    assert any("boom" in code.value for code in app.code)


def test_browser_style_url_is_accepted():
    from app import parse_github_url

    assert parse_github_url(
        "https://github.com/owner/repo/tree/main/src"
    ) == ("owner", "repo")
    assert parse_github_url(
        "https://github.com/owner/repo.git"
    ) == ("owner", "repo")

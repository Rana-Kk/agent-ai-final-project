
import pytest

import github.file_filter as file_filter
from github.errors import (
    GitHubFileNotFoundError,
    NoSourceFilesError,
    RateLimitError
)


def blob(path, size=10):
    return {"path": path, "type": "blob", "size": size}


def test_generated_and_build_folders_are_ignored():
    structure = [
        blob("Program.cs"),
        blob("bin/Debug/App.cs"),
        blob("obj/Temp.cs"),
        blob("src/target/Main.java"),
        blob("docs/vendor/lib.js"),
        blob("static/app.min.js"),
        blob("build.py"),
        {"path": "src", "type": "tree"}
    ]

    assert file_filter.filter_code_files(structure) == [
        "Program.cs", "build.py"
    ]


def test_entry_points_and_shallow_files_come_first():
    paths = ["a/b/deep.py", "util.py", "main.py", "z.py"]

    ordered = sorted(
        paths,
        key=lambda path: file_filter.reading_priority(path, 10)
    )

    assert ordered[0] == "main.py"
    assert ordered.index("util.py") < ordered.index("a/b/deep.py")


@pytest.fixture
def downloads(monkeypatch):
    calls = []

    def fake_get_file_content(owner, repo, path):
        calls.append(path)
        return "x" * sizes[path]

    sizes = {}
    monkeypatch.setattr(file_filter, "get_file_content", fake_get_file_content)

    return calls, sizes


def test_files_over_the_total_budget_are_skipped_without_download(
    monkeypatch, downloads
):
    calls, sizes = downloads
    sizes.update({"Program.cs": 40, "util/a.cs": 40, "util/b.cs": 40})

    monkeypatch.setattr(file_filter, "MAX_TOTAL_SOURCE_BYTES", 100)

    result = file_filter.get_repository_source_files(
        "o", "r", [blob(path, size) for path, size in sizes.items()]
    )

    assert list(result["source_files"]) == ["Program.cs", "util/a.cs"]
    assert result["total_source_size_bytes"] == 80
    assert result["skipped_files"]["util/b.cs"]["reason"] == (
        "Total size budget reached"
    )
    assert "util/b.cs" not in calls


def test_file_count_limit(monkeypatch, downloads):
    calls, sizes = downloads
    sizes.update({"a.py": 1, "b.py": 1, "c.py": 1})

    monkeypatch.setattr(file_filter, "MAX_SOURCE_FILES", 2)

    result = file_filter.get_repository_source_files(
        "o", "r", [blob(path, 1) for path in sizes]
    )

    assert len(result["source_files"]) == 2
    assert list(result["skipped_files"].values())[0]["reason"] == (
        "File count limit reached"
    )


def test_oversized_single_file_is_skipped(monkeypatch, downloads):
    calls, sizes = downloads
    sizes.update({"big.py": 500, "ok.py": 5})

    monkeypatch.setattr(file_filter, "MAX_FILE_SIZE_BYTES", 100)

    result = file_filter.get_repository_source_files(
        "o", "r", [blob("big.py", 500), blob("ok.py", 5)]
    )

    assert list(result["source_files"]) == ["ok.py"]
    assert result["skipped_files"]["big.py"]["reason"] == (
        "File exceeds size limit"
    )


def test_one_failed_download_does_not_stop_the_analysis(monkeypatch):
    def fake_get_file_content(owner, repo, path):
        if path == "broken.py":
            raise GitHubFileNotFoundError("A file could not be found.")
        return "print(1)\n"

    monkeypatch.setattr(file_filter, "get_file_content", fake_get_file_content)

    result = file_filter.get_repository_source_files(
        "o", "r", [blob("broken.py"), blob("fine.py")]
    )

    assert list(result["source_files"]) == ["fine.py"]
    assert "Could not be downloaded" in (
        result["skipped_files"]["broken.py"]["reason"]
    )


def test_rate_limit_during_download_stops_everything(monkeypatch):
    def fake_get_file_content(owner, repo, path):
        raise RateLimitError("limit")

    monkeypatch.setattr(file_filter, "get_file_content", fake_get_file_content)

    with pytest.raises(RateLimitError):
        file_filter.get_repository_source_files(
            "o", "r", [blob("a.py")]
        )


def test_no_source_files_is_reported_before_any_ai_call():
    with pytest.raises(NoSourceFilesError) as error:
        file_filter.require_source_files(
            {"source_files": {}, "skipped_files": {}}
        )

    assert "No supported source code files" in str(error.value)


def test_all_files_skipped_explains_why():
    with pytest.raises(NoSourceFilesError) as error:
        file_filter.require_source_files({
            "source_files": {},
            "skipped_files": {
                "big.py": {"reason": "File exceeds size limit"}
            }
        })

    assert "big.py (File exceeds size limit)" in str(error.value)


def test_source_files_present_passes():
    file_filter.require_source_files({"source_files": {"a.py": "x"}})

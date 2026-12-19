
from config.settings import (
    MAX_FILE_SIZE_BYTES,
    MAX_SOURCE_FILES,
    MAX_TOTAL_SOURCE_BYTES
)
from github.client import get_file_content
from github.errors import (
    GitHubError,
    NoSourceFilesError,
    RateLimitError
)


# Supported programming languages
CODE_EXTENSIONS = (
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".java", ".cpp", ".c", ".cs",
    ".php", ".go", ".rb", ".html", ".css",
    ".kt", ".rs", ".swift", ".sql", ".vue", ".dart"
)

# Generated or minified files that only waste the budget
IGNORED_SUFFIXES = (".min.js", ".min.css", ".d.ts")

# Folders that should be ignored
IGNORED_FOLDERS = (
    "node_modules",
    "venv",
    ".venv",
    ".git",
    "__pycache__",
    "dist",
    "build",
    "bin",
    "obj",
    "target",
    "out",
    "vendor",
    "coverage",
    ".next",
    ".gradle",
    ".pytest_cache",
    ".mypy_cache",
    "site-packages",
    ".idea",
    ".vscode"
)

# Files with these names (without extension) are read first, because
# they are the most likely to show what the program does.
ENTRY_POINT_NAMES = (
    "program", "main", "app", "index", "__main__", "server", "startup"
)


def filter_code_files(project_structure):
    """Select supported source code files."""

    code_files = []

    for item in project_structure:

        if item["type"] != "blob":
            continue

        file_path = item["path"]
        lowered_path = file_path.lower()
        folder_parts = lowered_path.split("/")[:-1]

        # Ignore unnecessary folders
        if any(
            folder in folder_parts
            for folder in IGNORED_FOLDERS
        ):
            continue

        # Ignore generated files
        if lowered_path.endswith(IGNORED_SUFFIXES):
            continue

        # Check supported file extensions
        if not lowered_path.endswith(CODE_EXTENSIONS):
            continue

        code_files.append(file_path)

    return code_files


def reading_priority(file_path: str, file_size: int) -> tuple:
    """
    Sort key: entry points first, then files closer to the root,
    then smaller files. Used to decide what fits in the budget.
    """

    file_name = file_path.lower().split("/")[-1]
    base_name = file_name.rsplit(".", 1)[0]

    return (
        0 if base_name in ENTRY_POINT_NAMES else 1,
        file_path.count("/"),
        file_size,
        file_path
    )


def analyze_file_size(content):
    """Analyze source code file size."""

    character_count = len(content)
    line_count = len(content.splitlines())
    size_bytes = len(content.encode("utf-8"))

    return {
        "characters": character_count,
        "lines": line_count,
        "size_bytes": size_bytes
    }


def get_repository_source_files(
    owner,
    repo,
    project_structure
):
    """
    Read supported source code files within a size budget.

    Files are read in priority order. Whatever does not fit the total
    budget, the file count limit or the single-file limit is listed in
    skipped_files with a reason, so the report can show what the AI
    did not see.
    """

    code_files = filter_code_files(project_structure)

    repository_files = {}
    file_statistics = {}
    skipped_files = {}

    # Get file sizes from GitHub tree
    file_sizes = {}

    for item in project_structure:

        if item["type"] == "blob":
            file_sizes[item["path"]] = item.get("size", 0)

    ordered_files = sorted(
        code_files,
        key=lambda path: reading_priority(path, file_sizes.get(path, 0))
    )

    total_size = 0

    for file_path in ordered_files:

        file_size = file_sizes.get(file_path, 0)

        if file_size > MAX_FILE_SIZE_BYTES:

            skipped_files[file_path] = {
                "size_bytes": file_size,
                "reason": "File exceeds size limit"
            }

            continue

        if len(repository_files) >= MAX_SOURCE_FILES:

            skipped_files[file_path] = {
                "size_bytes": file_size,
                "reason": "File count limit reached"
            }

            continue

        
        if total_size + file_size > MAX_TOTAL_SOURCE_BYTES:

            skipped_files[file_path] = {
                "size_bytes": file_size,
                "reason": "Total size budget reached"
            }

            continue

        try:
            content = get_file_content(
                owner,
                repo,
                file_path
            )

        except RateLimitError:
            raise

        except GitHubError as error:

            skipped_files[file_path] = {
                "size_bytes": file_size,
                "reason": f"Could not be downloaded: {error}"
            }

            continue

        if content is None:
            continue

        statistics = analyze_file_size(content)

        if statistics["size_bytes"] > MAX_FILE_SIZE_BYTES:

            skipped_files[file_path] = {
                "size_bytes": statistics["size_bytes"],
                "reason": "Decoded file exceeds size limit"
            }

            continue

        if total_size + statistics["size_bytes"] > MAX_TOTAL_SOURCE_BYTES:

            skipped_files[file_path] = {
                "size_bytes": statistics["size_bytes"],
                "reason": "Total size budget reached"
            }

            continue

        repository_files[file_path] = content

        file_statistics[file_path] = statistics

        total_size += statistics["size_bytes"]

    return {
        "source_files": repository_files,
        "file_statistics": file_statistics,
        "skipped_files": skipped_files,
        "total_source_size_bytes": total_size
    }


def require_source_files(repository_data: dict):
    """
    Stops before any AI call if there is no code to analyze,
    with a message that says why.
    """

    if repository_data.get("source_files"):
        return

    skipped = repository_data.get("skipped_files", {})

    if skipped:
        examples = "; ".join(
            f"{path} ({info.get('reason', 'skipped')})"
            for path, info in list(skipped.items())[:3]
        )

        raise NoSourceFilesError(
            f"None of the {len(skipped)} source file(s) in this "
            f"repository could be analyzed. For example: {examples}."
        )

    raise NoSourceFilesError(
        "No supported source code files were found in this "
        "repository, so there is nothing to analyze. Supported "
        "types: " + ", ".join(CODE_EXTENSIONS) + "."
    )

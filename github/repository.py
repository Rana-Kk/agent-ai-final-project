
from github.client import (
    get_repository_info,
    get_repository_languages,
    get_repository_tree,
    get_file_content
)


def get_repository_data(owner, repo):
    """Collect general information and project structure."""

    info = get_repository_info(owner, repo)

    languages = get_repository_languages(owner, repo)

    branch = info.get("default_branch", "main")

    tree_data = get_repository_tree(
        owner,
        repo,
        branch
    )

    project_structure = []

    for item in tree_data.get("tree", []):

        project_structure.append({
            "path": item.get("path", ""),
            "type": item.get("type", ""),
            "size": item.get("size", 0)
        })

    project_files = []
    project_folders = []

    for item in project_structure:

        if item["type"] == "blob":
            project_files.append(item["path"])

        elif item["type"] == "tree":
            project_folders.append(item["path"])

    readme_path = None

    for item in tree_data.get("tree", []):

        if item.get("type") != "blob":
            continue

        file_name = item.get("path", "").split("/")[-1].lower()

        if file_name.startswith("readme"):
            readme_path = item["path"]
            break

    readme_content = ""

    if readme_path is not None:

        content = get_file_content(
            owner,
            repo,
            readme_path
        )

        if content is not None:
            readme_content = content

    repository_data = {

        "repository": {
            "owner": owner,
            "name": repo,
            "full_name": info.get("full_name"),
            "description": info.get("description"),
            "created_at": info.get("created_at"),
            "default_branch": branch,
            "open_issues_count": info.get("open_issues_count")

        },

        "languages": languages,

        "project_structure": project_structure,

        "project_files": project_files,

        "project_folders": project_folders,
        
        "readme": {
            "path": readme_path,
            "content": readme_content
        },

        "tree_truncated": tree_data.get("truncated", False)
    }

    return repository_data

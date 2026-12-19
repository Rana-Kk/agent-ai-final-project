
import os
import base64
import time
import requests

from urllib.parse import quote
from dotenv import load_dotenv

from config.settings import GITHUB_TIMEOUT_SECONDS
from github.errors import (
    GitHubAccessError,
    GitHubError,
    GitHubFileNotFoundError,
    GitHubUnavailableError,
    RateLimitError,
    RepositoryEmptyError,
    RepositoryNotFoundError
)


load_dotenv()

BASE_URL = "https://api.github.com"
TIMEOUT = GITHUB_TIMEOUT_SECONDS


def get_github_headers():
    """Create GitHub API request headers."""

    headers = {
        "Accept": "application/vnd.github+json"
    }

    github_token = os.getenv("GITHUB_TOKEN")

    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    return headers


def _rate_limit_message(response) -> str:
    """Explains a rate limit and what to do about it."""

    message = "GitHub's request limit has been reached."

    reset_at = response.headers.get("X-RateLimit-Reset")

    if reset_at and str(reset_at).isdigit():
        minutes = max(1, round((int(reset_at) - time.time()) / 60))
        message += f" It resets in about {minutes} minute(s)."

    if os.getenv("GITHUB_TOKEN"):
        message += " Please wait and try again."
    else:
        message += (
            " Adding a GITHUB_TOKEN to the .env file raises the limit "
            "from 60 to 5,000 requests per hour."
        )

    return message


def _raise_for_github_status(response, resource: str):
    """Turns a GitHub error response into a readable error."""

    status = response.status_code

    if status < 400:
        return

    remaining = response.headers.get("X-RateLimit-Remaining")

    if status in (403, 429) and (
        remaining == "0" or "rate limit" in response.text.lower()
    ):
        raise RateLimitError(_rate_limit_message(response))

    if status == 404:
        if resource == "file":
            raise GitHubFileNotFoundError("A file could not be found.")

        raise RepositoryNotFoundError(
            "Repository not found. Please check the URL. If the "
            "repository is private, it can be read only when "
            "GITHUB_TOKEN in the .env file belongs to an account "
            "with access to it."
        )

    if status == 409:
        raise RepositoryEmptyError(
            "This repository is empty (it has no commits yet)."
        )

    if status == 401:
        raise GitHubAccessError(
            "GitHub rejected the GITHUB_TOKEN in the .env file. "
            "Check the token or remove it."
        )

    if status == 403:
        raise GitHubAccessError(
            "GitHub denied access to this repository (403). It may "
            "be private or restricted."
        )

    if status >= 500:
        raise GitHubUnavailableError(
            f"GitHub is temporarily unavailable ({status}). "
            "Please try again in a few minutes."
        )

    raise GitHubError(
        f"GitHub returned an unexpected response ({status})."
    )


def _get(api_url: str, resource: str = "repository"):
    """GET request with readable errors."""

    try:
        response = requests.get(
            api_url,
            headers=get_github_headers(),
            timeout=TIMEOUT
        )

    except requests.exceptions.Timeout as error:
        raise GitHubUnavailableError(
            "GitHub did not respond in time. Please try again."
        ) from error

    except requests.exceptions.ConnectionError as error:
        raise GitHubUnavailableError(
            "Could not connect to GitHub. Please check the "
            "internet connection."
        ) from error

    _raise_for_github_status(response, resource)

    return response


def get_repository_info(owner, repo):
    """Get general information about a GitHub repository."""

    api_url = f"{BASE_URL}/repos/{owner}/{repo}"

    return _get(api_url).json()


def get_repository_languages(owner, repo):
    """Get programming languages used in a repository."""

    api_url = f"{BASE_URL}/repos/{owner}/{repo}/languages"

    return _get(api_url).json()


def get_repository_tree(owner, repo, branch):
    """Get all files and folders in a repository."""

    encoded_branch = quote(branch, safe="")

    api_url = (
        f"{BASE_URL}/repos/{owner}/{repo}"
        f"/git/trees/{encoded_branch}?recursive=1"
    )

    return _get(api_url).json()


def get_file_content(owner, repo, file_path):
    """Get the content of a specific repository file."""

    encoded_path = quote(file_path, safe="/")

    api_url = (
        f"{BASE_URL}/repos/{owner}/{repo}"
        f"/contents/{encoded_path}"
    )

    file_data = _get(api_url, resource="file").json()

    if file_data.get("encoding") != "base64":
        raise ValueError(
            f"Unsupported file encoding: {file_path}"
        )

    encoded_content = file_data.get("content", "")

    decoded_content = base64.b64decode(encoded_content)

    return decoded_content.decode(
        "utf-8",
        errors="replace"
    )

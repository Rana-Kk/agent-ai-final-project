
import base64

import pytest
import requests

import github.client as client
from github.errors import (
    GitHubAccessError,
    GitHubFileNotFoundError,
    GitHubUnavailableError,
    RateLimitError,
    RepositoryEmptyError,
    RepositoryNotFoundError
)


class FakeResponse:
    def __init__(self, status_code=200, payload=None, headers=None, text=""):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.headers = headers or {}
        self.text = text

    def json(self):
        return self._payload


@pytest.fixture
def respond(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)

    def install(response=None, error=None):
        def fake_get(url, headers, timeout):
            if error:
                raise error
            return response

        monkeypatch.setattr(client.requests, "get", fake_get)

    return install


def test_successful_call_returns_json(respond):
    respond(FakeResponse(200, {"default_branch": "main"}))

    assert client.get_repository_info("o", "r") == {
        "default_branch": "main"
    }


def test_missing_repository_mentions_private_repositories(respond):
    respond(FakeResponse(404))

    with pytest.raises(RepositoryNotFoundError) as error:
        client.get_repository_info("o", "r")

    assert "private" in str(error.value)
    assert "GITHUB_TOKEN" in str(error.value)


def test_empty_repository_is_named(respond):
    respond(FakeResponse(409, text="Git Repository is empty."))

    with pytest.raises(RepositoryEmptyError) as error:
        client.get_repository_tree("o", "r", "main")

    assert "empty" in str(error.value)


def test_rate_limit_without_token_suggests_adding_one(respond):
    respond(FakeResponse(
        403,
        headers={"X-RateLimit-Remaining": "0"},
        text="API rate limit exceeded"
    ))

    with pytest.raises(RateLimitError) as error:
        client.get_repository_info("o", "r")

    assert "GITHUB_TOKEN" in str(error.value)


def test_rate_limit_with_token_asks_to_wait(respond, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "abc")
    respond(FakeResponse(
        403,
        headers={"X-RateLimit-Remaining": "0"},
        text="API rate limit exceeded"
    ))

    with pytest.raises(RateLimitError) as error:
        client.get_repository_info("o", "r")

    assert "wait" in str(error.value).lower()
    assert "Adding a GITHUB_TOKEN" not in str(error.value)


def test_forbidden_without_rate_limit_is_an_access_error(respond):
    respond(FakeResponse(403, text="Forbidden"))

    with pytest.raises(GitHubAccessError):
        client.get_repository_info("o", "r")


def test_bad_token_is_reported(respond):
    respond(FakeResponse(401))

    with pytest.raises(GitHubAccessError) as error:
        client.get_repository_info("o", "r")

    assert "GITHUB_TOKEN" in str(error.value)


def test_github_outage_is_reported(respond):
    respond(FakeResponse(503))

    with pytest.raises(GitHubUnavailableError):
        client.get_repository_info("o", "r")


@pytest.mark.parametrize("failure", [
    requests.exceptions.Timeout(),
    requests.exceptions.ConnectionError()
])
def test_network_problems_are_reported(respond, failure):
    respond(error=failure)

    with pytest.raises(GitHubUnavailableError):
        client.get_repository_info("o", "r")


def test_missing_file_is_not_reported_as_missing_repository(respond):
    respond(FakeResponse(404))

    with pytest.raises(GitHubFileNotFoundError):
        client.get_file_content("o", "r", "gone.py")


def test_file_content_is_decoded(respond):
    encoded = base64.b64encode("print('hi')\n".encode()).decode()

    respond(FakeResponse(200, {"encoding": "base64", "content": encoded}))

    assert client.get_file_content("o", "r", "a.py") == "print('hi')\n"

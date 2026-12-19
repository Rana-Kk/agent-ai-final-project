
from app_errors import UserFacingError


class GitHubError(UserFacingError):
    """Base class for problems while reading GitHub."""


class RepositoryNotFoundError(GitHubError):
    pass


class RepositoryEmptyError(GitHubError):
    pass


class RateLimitError(GitHubError):
    pass


class GitHubAccessError(GitHubError):
    pass


class GitHubUnavailableError(GitHubError):
    pass


class GitHubFileNotFoundError(GitHubError):
    pass


class NoSourceFilesError(UserFacingError):
    """The repository has nothing the system can analyze."""


class UserFacingError(Exception):
    """
    An error whose message is written for the instructor and can be
    shown on screen as is. Anything else is treated as a bug.
    """


class InvalidRepositoryURLError(UserFacingError, ValueError):
    """The GitHub URL could not be understood."""

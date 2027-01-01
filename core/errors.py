"""Application-level exceptions."""
class AuthorizationDenied(PermissionError):
    """The actor does not hold the required permission."""


class ConfigurationFailure(RuntimeError):
    """Application configuration is invalid."""

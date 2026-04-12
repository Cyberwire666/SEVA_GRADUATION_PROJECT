class SevaError(Exception):
    """Base exception for the project."""


class ConfigurationError(SevaError):
    """Raised when configuration is invalid or missing."""


class ExternalServiceError(SevaError):
    """Raised when an external service fails."""
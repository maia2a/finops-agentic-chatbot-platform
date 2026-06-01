class FinOpsPlatformError(Exception):
    """Base platform error."""

    def __init__(self, message: str, code: str = "platform_error"):
        self.message = message
        self.code = code
        super().__init__(message)


class ValidationError(FinOpsPlatformError):
    def __init__(self, message: str):
        super().__init__(message, code="validation_error")


class SecurityError(FinOpsPlatformError):
    def __init__(self, message: str):
        super().__init__(message, code="security_error")


class RetrievalError(FinOpsPlatformError):
    def __init__(self, message: str):
        super().__init__(message, code="retrieval_error")

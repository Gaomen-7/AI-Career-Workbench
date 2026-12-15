"""Unified application errors mapped to {code, message, request_id} responses."""


class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class DatabaseUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="database_unavailable",
            message="Database connection failed",
            status_code=503,
        )
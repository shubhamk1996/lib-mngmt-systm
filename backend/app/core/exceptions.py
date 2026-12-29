class AppError(Exception):
    """A business error that is safe to show to the user."""

    status_code = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class TooManyRequestsError(AppError):
    status_code = 429


class ConflictError(AppError):
    status_code = 409

"""Domain errors that services raise and the API turns into clean JSON."""
from rest_framework.response import Response
from rest_framework.views import exception_handler


class FaceLockError(Exception):
    status_code = 400
    code = "error"

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code


class QualityError(FaceLockError):
    code = "poor_quality"


class NotFoundError(FaceLockError):
    status_code = 404
    code = "not_found"


class ForbiddenError(FaceLockError):
    status_code = 403
    code = "forbidden"


def api_exception_handler(exc, context):
    if isinstance(exc, FaceLockError):
        return Response({"error": exc.code, "detail": exc.message}, status=exc.status_code)
    return exception_handler(exc, context)

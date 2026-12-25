"""Safe transaction boundaries and redacted, user-friendly error responses."""
from functools import wraps
import logging

from django.db import DatabaseError, IntegrityError, transaction
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.utils.translation import get_language

logger = logging.getLogger("amicooked.safety")


def log_failure(operation, exc, outcome="failed"):
    # Never record the raw exception, SQL, form data, user identifier or URL.
    logger.error("operation=%s error=%s outcome=%s", operation, type(exc).__name__, outcome)


def failure_response(status=503):
    # No request context: a failed database may also make session/auth queries fail.
    tr = get_language() == "tr"
    messages = {
        400: ("Invalid request.", "Geçersiz istek."),
        403: ("This request is not allowed.", "Bu isteğe izin verilmiyor."),
        404: ("This page was not found.", "Bu sayfa bulunamadı."),
        409: ("The changes could not be saved.", "Değişiklikler kaydedilemedi."),
        500: ("Something went wrong.", "Beklenmeyen bir hata oluştu."),
        503: ("The service is temporarily unavailable.", "Hizmet geçici olarak kullanılamıyor."),
    }
    title = messages.get(status, messages[500])[tr]
    html = render_to_string("errors/failure.html", {"tr": tr, "status_code": status, "error_title": title})
    response = HttpResponse(html, status=status)
    response["Cache-Control"] = "no-store"
    if status == 503:
        response["Retry-After"] = "30"
    return response


def atomic_operation(view):
    """Group related DB writes; catch DB errors AFTER the atomic block unwinds."""
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        try:
            with transaction.atomic():
                return view(request, *args, **kwargs)
        except DatabaseError as exc:
            log_failure(f"{view.__module__}.{view.__name__}", exc, "transaction_failed")
            return failure_response(409 if isinstance(exc, IntegrityError) else 503)
    return wrapped


class DatabaseFailureMiddleware:
    """Handle database failures from otherwise read-only views."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, DatabaseError):
            log_failure("database_request", exception)
            return failure_response(409 if isinstance(exception, IntegrityError) else 503)
        return None


class RedactedRequestFilter(logging.Filter):
    """Strip paths, tokens, SQL values, PII and tracebacks from request logs."""
    def filter(self, record):
        status = getattr(record, "status_code", None)
        exception_type = record.exc_info[0].__name__ if record.exc_info else "none"
        record.msg = "event=%s status=%s error=%s"
        record.args = (record.name, status or "-", exception_type)
        record.exc_info = None
        record.exc_text = None
        record.stack_info = None
        # Other handlers should not have access to the raw request.
        if hasattr(record, "request"):
            del record.request
        return True


def bad_request(request, exception=None):
    return failure_response(400)


def forbidden(request, exception=None):
    return failure_response(403)


def not_found(request, exception=None):
    return failure_response(404)


def server_error(request):
    return failure_response(500)


def csrf_failure(request, reason=""):
    return failure_response(403)

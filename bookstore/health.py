"""Health check: GET /health/ повертає стан бази даних і кешу (для Render, Docker і моніторингу)."""

from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse

HEALTH_PATH = "/health/"


def _check_database() -> str:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return "ok"
    except Exception as exc:  # noqa: BLE001 - будь-яка помилка БД означає "unhealthy"
        return f"error: {exc.__class__.__name__}"


def _check_cache() -> str:
    try:
        cache.set("health:ping", "pong", 10)
        return "ok" if cache.get("health:ping") == "pong" else "error: no value"
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc.__class__.__name__}"


def health(request):
    checks = {"database": _check_database(), "cache": _check_cache()}
    healthy = all(value == "ok" for value in checks.values())
    return JsonResponse({"status": "ok" if healthy else "error", **checks}, status=200 if healthy else 503)


class HealthCheckMiddleware:
    """Відповідає на /health/ раніше за перевірку ALLOWED_HOSTS і HTTPS-редирект.

    Health check платформи (Render, Docker) звертається по HTTP і з внутрішнім Host.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == HEALTH_PATH:
            return health(request)
        return self.get_response(request)

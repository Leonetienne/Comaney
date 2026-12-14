"""
Unit tests for AppErrorHeaderMiddleware through Django's request handler.

No DB required. Run with: venv/bin/pytest tests/unit/test_app_error_middleware.py -v
"""
import logging
import sys
import types

import pytest

django = pytest.importorskip("django")
from django.conf import settings  # noqa: E402

if not settings.configured:
    settings.configure(
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    )
    django.setup()

from django.http import HttpResponse, JsonResponse  # noqa: E402
from django.test import Client, override_settings  # noqa: E402
from django.urls import path  # noqa: E402

from comaney import app_error  # noqa: E402
from comaney.middleware import error_logger  # noqa: E402


def _boom(request):
    raise RuntimeError("boom")


def _preset(request):
    response = HttpResponse(status=409)
    response[app_error.APP_ERROR_HEADER] = "Preset text"
    return response


_urls = types.ModuleType("app_error_test_urls")
_urls.urlpatterns = [
    path("ok/", lambda r: HttpResponse("ok")),
    path("json/", lambda r: JsonResponse({"error": "Invalid JSON body."}, status=400)),
    path("preset/", _preset),
    path("boom/", _boom),
]
sys.modules[_urls.__name__] = _urls

pytestmark = pytest.mark.usefixtures("app_settings")


@pytest.fixture
def app_settings():
    with override_settings(
        ROOT_URLCONF=_urls.__name__,
        MIDDLEWARE=["comaney.middleware.AppErrorHeaderMiddleware"],
        ALLOWED_HOSTS=["testserver"],
        DEBUG=False,
    ):
        yield


@pytest.fixture
def client():
    return Client(raise_request_exception=False)


def test_success_has_no_error_header(client):
    assert app_error.APP_ERROR_HEADER not in client.get("/ok/")


def test_not_found_uses_reason_phrase(client):
    response = client.get("/missing/")
    assert response.status_code == 404
    assert response[app_error.APP_ERROR_HEADER] == "Not Found"
    assert app_error.APP_ERROR_ID_HEADER not in response


def test_json_error_uses_its_message(client):
    assert client.get("/json/")[app_error.APP_ERROR_HEADER] == "Invalid JSON body."


def test_view_set_header_is_kept(client):
    assert client.get("/preset/")[app_error.APP_ERROR_HEADER] == "Preset text"


def test_uncaught_exception_gets_logged_id(client, caplog):
    with caplog.at_level(logging.ERROR, logger=error_logger.name):
        error_logger.propagate = True
        try:
            response = client.get("/boom/")
        finally:
            error_logger.propagate = False
    assert response.status_code == 500
    assert response[app_error.APP_ERROR_HEADER] == "Internal Server Error"
    error_id = response[app_error.APP_ERROR_ID_HEADER]
    record = next(r for r in caplog.records if r.name == error_logger.name)
    assert record.getMessage().startswith(f"{error_id} unhandled exception on /boom/")
    assert record.exc_info[0] is RuntimeError

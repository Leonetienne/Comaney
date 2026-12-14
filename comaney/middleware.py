import logging

from django.conf import settings
from django.core.signals import got_request_exception
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone

from comaney import app_error


_LAST_SEEN_THROTTLE_SECONDS = 300

error_logger = logging.getLogger("comaney.errors")


def _log_uncaught_exception(sender, request=None, **kwargs):
    # sent from inside Django's except block, so exc_info is still set
    error_id = app_error.new_error_id()
    if request is not None:
        request.app_error_id = error_id
    path = getattr(request, "path", "?")
    error_logger.error("%s unhandled exception on %s", error_id, path, exc_info=True)


got_request_exception.connect(_log_uncaught_exception, dispatch_uid="comaney.app_error")


class AppErrorHeaderMiddleware:
    """Sets X-App-Error (and X-App-Error-Id after an uncaught exception) on every status >= 400."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code < 400:
            return response
        if app_error.APP_ERROR_HEADER not in response:
            body = None if response.streaming else response.content
            response[app_error.APP_ERROR_HEADER] = app_error.error_text(
                response.status_code,
                response.reason_phrase,
                response.get("Content-Type", ""),
                body,
            )
        error_id = getattr(request, "app_error_id", None)
        if error_id and app_error.APP_ERROR_ID_HEADER not in response:
            response[app_error.APP_ERROR_ID_HEADER] = error_id
        return response


class LastSeenMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        feuser_id = request.session.get("feuser_id")
        if feuser_id:
            now = timezone.now()
            last = request.session.get("_last_seen_ts", 0)
            if (now.timestamp() - last) >= _LAST_SEEN_THROTTLE_SECONDS:
                from feusers.models import FeUser
                FeUser.objects.filter(pk=feuser_id).update(last_seen=now)
                request.session["_last_seen_ts"] = now.timestamp()
        return response


class SystemMisconfiguredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.misconfigured = getattr(settings, "SYSTEM_MISCONFIGURED", False)
        self.message = getattr(settings, "SYSTEM_MISCONFIGURED_MSG", "")

    def __call__(self, request):
        if self.misconfigured:
            html = render_to_string("misconfigured.html", {"message": self.message})
            return HttpResponse(html, status=500)
        return self.get_response(request)

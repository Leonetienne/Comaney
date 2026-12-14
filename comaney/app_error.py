"""Error headers for logbunny, which reads them from the proxy log as $upstream_http_x_app_error(_id)."""
import json
import re
import secrets

APP_ERROR_HEADER = "X-App-Error"
APP_ERROR_ID_HEADER = "X-App-Error-Id"

MAX_TEXT_LENGTH = 200
_JSON_SNIFF_LIMIT = 64 * 1024
_UNSAFE_CHARS = re.compile(r"[^\x20-\x7e]+")


def new_error_id() -> str:
    return f"E-{secrets.token_hex(6)}"


def header_text(text: str) -> str:
    """Single line, printable ASCII, at most MAX_TEXT_LENGTH chars."""
    cleaned = " ".join(_UNSAFE_CHARS.sub(" ", text).split())
    if len(cleaned) > MAX_TEXT_LENGTH:
        cleaned = cleaned[: MAX_TEXT_LENGTH - 3].rstrip() + "..."
    return cleaned


def json_error_message(content_type: str, body: bytes) -> str | None:
    if not content_type.startswith("application/json") or len(body) > _JSON_SNIFF_LIMIT:
        return None
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None
    message = data.get("error") if isinstance(data, dict) else None
    return message if isinstance(message, str) and message.strip() else None


def error_text(status: int, reason_phrase: str, content_type: str, body: bytes | None) -> str:
    message = json_error_message(content_type, body) if body is not None else None
    return header_text(message or reason_phrase or f"HTTP {status}")

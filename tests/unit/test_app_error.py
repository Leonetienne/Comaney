"""
Unit tests for the logbunny error header text (comaney/app_error.py).

Run with: venv/bin/pytest tests/unit/test_app_error.py -v
"""
import json
import re

from comaney import app_error


def test_json_error_message_wins_over_reason_phrase():
    body = json.dumps({"error": "Invalid JSON body."}).encode()
    assert app_error.error_text(400, "Bad Request", "application/json", body) == "Invalid JSON body."


def test_html_body_falls_back_to_reason_phrase():
    assert app_error.error_text(404, "Not Found", "text/html; charset=utf-8", b"<h1>x</h1>") == "Not Found"


def test_streaming_body_falls_back_to_reason_phrase():
    assert app_error.error_text(403, "Forbidden", "application/json", None) == "Forbidden"


def test_header_text_is_single_line_ascii_and_capped():
    text = app_error.header_text("Bad\r\nInjected: yes  Ümlaut " + "x" * 500)
    assert "\n" not in text and "\r" not in text
    assert text.isascii()
    assert text.startswith("Bad Injected: yes mlaut")
    assert len(text) == app_error.MAX_TEXT_LENGTH and text.endswith("...")


def test_error_id_format():
    assert re.fullmatch(r"E-[0-9a-f]{12}", app_error.new_error_id())

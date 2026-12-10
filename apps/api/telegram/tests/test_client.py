"""The thin client (research R1): errors by kind, and the token in no log or exception."""

import logging

import pytest
import requests
import responses

from telegram import client

TOKEN = "987654:live-token-that-must-stay-secret"
URL = f"https://api.telegram.org/bot{TOKEN}/sendMessage"


@pytest.fixture(autouse=True)
def _live(settings):
    settings.TELEGRAM_FAKE = False
    settings.TELEGRAM_BOT_TOKEN = TOKEN


@responses.activate
def test_a_good_answer_gives_the_result():
    responses.post(URL, json={"ok": True, "result": {"message_id": 7}})
    assert client.call("sendMessage", chat_id=1, text="hi") == {"message_id": 7}


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (403, client.Blocked),
        (400, client.Refused),
        (401, client.Refused),
        (500, client.Outage),
        (502, client.Outage),
    ],
)
@responses.activate
def test_errors_are_mapped(status, error):
    responses.post(URL, json={"ok": False}, status=status)
    with pytest.raises(error):
        client.call("sendMessage", chat_id=1, text="hi")


@responses.activate
def test_too_many_requests_says_how_long_to_wait():
    responses.post(URL, json={"ok": False, "parameters": {"retry_after": 12}}, status=429)
    with pytest.raises(client.RetryAfter) as caught:
        client.call("sendMessage", chat_id=1, text="hi")
    assert caught.value.seconds == 12


@responses.activate
def test_an_answer_that_is_not_json_is_an_outage():
    responses.post(URL, body="<html>bad gateway</html>", status=502)
    with pytest.raises(client.Outage):
        client.call("sendMessage", chat_id=1, text="hi")


@responses.activate
def test_the_token_is_in_no_exception_and_no_log(caplog):
    # what requests really raises names the full URL
    failure = requests.ConnectionError(f"Max retries exceeded with url: /bot{TOKEN}/sendMessage")
    responses.post(URL, body=failure)
    with caplog.at_level(logging.DEBUG), pytest.raises(client.Outage) as caught:
        client.call("sendMessage", chat_id=1, text="hi")
    error = caught.value
    assert TOKEN not in str(error)
    assert error.__suppress_context__ and error.__cause__ is None
    assert TOKEN not in caplog.text


# ── slice 021: uploads, refusals in Telegram's words, and "did it arrive?" ───────────────────


@responses.activate
def test_files_go_as_a_form_with_the_rest_as_json():
    responses.post(URL, json={"ok": True, "result": True})
    client.call(
        "sendMessage",
        files={"photo0": ("photo0.jpg", b"picture-bytes")},
        chat_id=-5,
        media=[{"type": "photo", "media": "attach://photo0"}],
        caption="plain words",
    )
    sent = responses.calls[0].request
    body = sent.body
    assert isinstance(body, bytes)
    assert "multipart/form-data" in str(sent.headers["Content-Type"])
    assert b"picture-bytes" in body
    assert b'[{"type": "photo", "media": "attach://photo0"}]' in body
    assert b"plain words" in body and b'"plain words"' not in body


@responses.activate
def test_the_reason_is_kept_apart_from_the_message():
    responses.post(URL, json={"ok": False, "description": "Bad Request: secret"}, status=400)
    with pytest.raises(client.Refused) as caught:
        client.call("sendMessage", chat_id=1, text="hi")
    assert caught.value.reason == "Bad Request: secret"
    assert "secret" not in str(caught.value)


@pytest.mark.parametrize(
    ("failure", "maybe_done"),
    [(requests.ConnectTimeout(), False), (requests.ReadTimeout(), True)],
)
@responses.activate
def test_an_outage_says_whether_it_may_have_arrived(failure, maybe_done):
    responses.post(URL, body=failure)
    with pytest.raises(client.Outage) as caught:
        client.call("sendMessage", chat_id=1, text="hi")
    assert caught.value.maybe_done is maybe_done


def test_urllib3_never_logs_request_paths(settings):
    assert settings.LOGGING["loggers"]["urllib3"]["level"] == "WARNING"

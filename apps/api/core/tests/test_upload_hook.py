from rest_framework.test import APIClient

HOOK = "/api/v1/internal/uploads/hook/"
EVENT = {"Type": "post-finish", "Event": {"Upload": {"ID": "abc123", "Size": 10}}}


def test_hook_rejects_missing_or_wrong_secret():
    client = APIClient()
    assert client.post(HOOK, EVENT, format="json").status_code == 403
    assert client.post(HOOK, EVENT, format="json", HTTP_X_HOOK_SECRET="nope").status_code == 403


def test_hook_accepts_header_or_token_param():
    client = APIClient()
    assert (
        client.post(HOOK, EVENT, format="json", HTTP_X_HOOK_SECRET="test-hook-secret").status_code
        == 200
    )
    assert client.post(f"{HOOK}?token=test-hook-secret", EVENT, format="json").status_code == 200

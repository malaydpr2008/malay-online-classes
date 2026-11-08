import importlib

import pytest
import requests
import responses

from ytsync import client as yt
from ytsync.client import FixtureTransport, LiveTransport, YouTubeClient, YouTubeError

PL = "PLmocDemo01"
API = yt.BASE_URL


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(yt.time, "sleep", lambda _s: None)


def live():
    return YouTubeClient(LiveTransport("test-key"))


def error(status, reason):
    return {"error": {"code": status, "errors": [{"reason": reason}]}}


@responses.activate
def test_live_playlist_items_pages_and_units():
    responses.get(
        API + "playlistItems",
        json={"items": [{"contentDetails": {"videoId": f"vid{i:08d}"}} for i in range(50)],
              "nextPageToken": "P2"},
        match=[responses.matchers.query_param_matcher(
            {"part": "snippet,contentDetails,status", "playlistId": PL, "maxResults": "50",
             "key": "test-key"})],
    )  # fmt: skip
    responses.get(
        API + "playlistItems",
        json={"items": [{"contentDetails": {"videoId": "vidlast0001"}}]},
        match=[responses.matchers.query_param_matcher(
            {"part": "snippet,contentDetails,status", "playlistId": PL, "maxResults": "50",
             "pageToken": "P2", "key": "test-key"})],
    )  # fmt: skip
    client = live()
    ids = client.playlist_items(PL)
    assert len(ids) == 51 and ids[-1] == "vidlast0001"
    assert client.units == 2


@responses.activate
def test_live_videos_batches_of_50():
    responses.get(API + "videos", json={"items": []})
    client = live()
    client.videos([f"vid{i:08d}" for i in range(120)] + ["vid00000000"])  # duplicate ignored
    assert client.units == 3
    assert len(responses.calls) == 3


@pytest.mark.parametrize(
    ("status", "reason", "kind"),
    [
        (400, "keyInvalid", "key_rejected"),
        (403, "accessNotConfigured", "key_rejected"),
        (403, "forbidden", "key_rejected"),
        (403, "quotaExceeded", "quota"),
        (403, "dailyLimitExceeded", "quota"),
        (403, "playlistItemsNotAccessible", "unreadable"),
        (404, "playlistNotFound", "unreadable"),
    ],
)
@responses.activate
def test_error_mapping(status, reason, kind):
    responses.get(API + "playlistItems", status=status, json=error(status, reason))
    client = live()
    with pytest.raises(YouTubeError) as caught:
        client.playlist_items(PL)
    assert caught.value.kind == kind
    assert client.units == 1


@responses.activate
def test_server_errors_retry_then_outage():
    responses.get(API + "videos", status=503, json={})
    with pytest.raises(YouTubeError) as caught:
        live().videos(["mocvid00001"])
    assert caught.value.kind == "outage"
    assert len(responses.calls) == 3  # first try + 2 retries


@responses.activate
def test_timeout_retries_then_recovers():
    responses.get(API + "videos", body=requests.Timeout())
    responses.get(API + "videos", json={"items": [{"id": "mocvid00001"}]})
    assert list(live().videos(["mocvid00001"])) == ["mocvid00001"]


@responses.activate
def test_playlist_without_items_is_unreadable():
    responses.get(API + "playlists", json={"items": []})
    with pytest.raises(YouTubeError) as caught:
        live().playlist(PL)
    assert caught.value.kind == "unreadable"


def test_fixture_transport_base_and_variants():
    base = YouTubeClient(FixtureTransport())
    assert base.playlist(PL)["snippet"]["title"] == "Physics on YouTube"
    assert base.playlist_items(PL) == ["mocvid00001", "mocvid00002", "mocvid00003"]
    v2 = YouTubeClient(FixtureTransport("v2"))
    assert v2.playlist_items(PL)[-1] == "mocvid00004"
    found = v2.videos(["mocvid00001", "mocvid00004"])
    assert found["mocvid00001"]["snippet"]["title"].endswith("(updated)")
    v3 = YouTubeClient(FixtureTransport("v3"))
    assert "mocvid00002" not in v3.videos(["mocvid00001", "mocvid00002"])


def test_fixture_transport_errors():
    with pytest.raises(YouTubeError) as caught:
        YouTubeClient(FixtureTransport("key_invalid")).playlist(PL)
    assert caught.value.kind == "key_rejected"
    with pytest.raises(YouTubeError) as caught:
        YouTubeClient(FixtureTransport()).playlist_items("PLunknown0000")
    assert caught.value.kind == "unreadable"


def test_get_client_without_key(settings):
    settings.YOUTUBE_FIXTURES = False
    settings.YOUTUBE_API_KEY = ""
    assert not yt.configured()
    with pytest.raises(YouTubeError) as caught:
        yt.get_client()
    assert caught.value.kind == "no_key"


def test_get_client_picks_transport(settings):
    settings.YOUTUBE_FIXTURES = True
    assert isinstance(yt.get_client("v2").transport, FixtureTransport)
    settings.YOUTUBE_FIXTURES = False
    settings.YOUTUBE_API_KEY = "k"
    assert isinstance(yt.get_client().transport, LiveTransport)


def test_production_never_reads_fixtures(monkeypatch):
    monkeypatch.setenv("YOUTUBE_FIXTURES", "true")
    spec = importlib.util.find_spec("config.settings.prod")
    assert spec is not None and spec.origin is not None
    source = spec.origin
    with open(source, encoding="utf-8") as handle:
        text = handle.read()
    # prod.py forces it off after reading base (it can't be switched on by the environment)
    assert "\nYOUTUBE_FIXTURES = False" in text

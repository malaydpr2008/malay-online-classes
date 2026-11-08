import pytest

from ytsync.parse import duration_seconds, playlist_id, video_state

PL = "PLmocDemo01"


@pytest.mark.parametrize(
    "text",
    [
        f"https://www.youtube.com/playlist?list={PL}",
        f"https://youtube.com/watch?v=mocvid00001&list={PL}&index=2",
        f"https://m.youtube.com/playlist?list={PL}",
        f"youtube.com/playlist?list={PL}",
        f"https://youtu.be/mocvid00001?list={PL}",
        PL,
        f"  {PL}  ",
    ],
)
def test_playlist_id_from_links(text):
    assert playlist_id(text) == PL


@pytest.mark.parametrize(
    "text",
    [
        "",
        "https://example.com/playlist?list=PLmocDemo01",
        "https://www.youtube.com/watch?v=mocvid00001",
        "https://www.youtube.com/playlist?list=WL",
        "https://www.youtube.com/playlist?list=LLabcdefghijkl",
        "https://www.youtube.com/watch?v=x&list=RDmocvid00001",
        "short",
        "has spaces in it and more",
    ],
)
def test_playlist_id_refused(text):
    assert playlist_id(text) is None


@pytest.mark.parametrize(
    ("value", "seconds"),
    [
        ("PT15M33S", 933),
        ("PT1H2M", 3720),
        ("P1DT2H", 93600),
        ("PT45S", 45),
        ("PT0S", None),
        ("P0D", None),
        ("", None),
        (None, None),
        ("garbage", None),
    ],
)
def test_duration_seconds(value, seconds):
    assert duration_seconds(value) == seconds


def resource(**overrides):
    base: dict = {
        "id": "mocvid00001",
        "snippet": {
            "title": "Motion",
            "description": "About motion",
            "liveBroadcastContent": "none",
            "thumbnails": {
                "high": {"url": "https://i.ytimg.com/vi/mocvid00001/hqdefault.jpg"},
                "maxres": {"url": "https://i.ytimg.com/vi/mocvid00001/maxresdefault.jpg"},
            },
        },
        "contentDetails": {"duration": "PT10M"},
        "status": {"privacyStatus": "unlisted", "uploadStatus": "processed", "embeddable": True},
    }
    for key, value in overrides.items():
        base[key] = {**base.get(key, {}), **value} if isinstance(value, dict) else value
    return base


def test_available_video():
    state = video_state("mocvid00001", resource())
    assert state.available and not state.upcoming
    assert state.title == "Motion" and state.duration == 600
    assert state.thumbnail.endswith("maxresdefault.jpg")
    assert not state.has_localizations and state.hi_title == ""


def test_hindi_localizations():
    state = video_state(
        "mocvid00001",
        resource(localizations={"hi": {"title": "गति", "description": "गति के बारे में"}}),
    )
    assert state.has_localizations and state.hi_title == "गति"


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"status": {"privacyStatus": "private"}}, "private"),
        ({"status": {"uploadStatus": "uploaded"}}, "processing"),
        ({"status": {"embeddable": False}}, "not_embeddable"),
        ({"contentDetails": {"regionRestriction": {"blocked": ["IN", "PK"]}}}, "blocked"),
        ({"contentDetails": {"regionRestriction": {"allowed": ["US"]}}}, "blocked"),
    ],
)
def test_unavailable_reasons(overrides, reason):
    state = video_state("mocvid00001", resource(**overrides))
    assert not state.available and state.reason == reason


def test_missing_video_is_unavailable():
    state = video_state("mocvid00001", None)
    assert not state.available and state.reason == "missing"


def test_allowed_in_india_is_available():
    state = video_state(
        "mocvid00001", resource(contentDetails={"regionRestriction": {"allowed": ["IN"]}})
    )
    assert state.available


def test_upcoming_live_is_skipped():
    state = video_state(
        "mocvid00001",
        resource(snippet={"liveBroadcastContent": "upcoming"}, contentDetails={"duration": "P0D"}),
    )
    assert state.available and state.upcoming

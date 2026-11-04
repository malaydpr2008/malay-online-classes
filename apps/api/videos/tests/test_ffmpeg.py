"""Pure parts of the ffmpeg layer: probe parsing, ladder choice, commands, thumbnail VTT (R4)."""

import pytest

from videos.ffmpeg import (
    Probe,
    ProbeError,
    Rung,
    hls_command,
    ladder,
    parse_probe,
    thumbnails_vtt,
)


def probe_json(width=1920, height=1080, duration="61.5", audio=True, rotate=None):
    video = {"codec_type": "video", "width": width, "height": height}
    if rotate is not None:
        video["side_data_list"] = [{"rotation": rotate}]
    streams = [video] + ([{"codec_type": "audio"}] if audio else [])
    return {"streams": streams, "format": {"duration": duration}}


def test_parse_probe():
    info = parse_probe(probe_json())
    assert info == Probe(duration=61.5, width=1920, height=1080, has_audio=True)


def test_rotated_phone_video_is_portrait():
    info = parse_probe(probe_json(rotate=-90))
    assert (info.width, info.height) == (1080, 1920) and info.portrait


@pytest.mark.parametrize(
    "data",
    [
        {"streams": [{"codec_type": "audio"}], "format": {"duration": "3"}},
        probe_json(duration="N/A"),
        probe_json(width=0),
        {"streams": [{"codec_type": "video", "width": 10, "height": 10,
                      "disposition": {"attached_pic": 1}}], "format": {"duration": "3"}},
    ],
)  # fmt: skip
def test_not_a_video(data):
    with pytest.raises(ProbeError):
        parse_probe(data)


@pytest.mark.parametrize(
    ("size", "heights"),
    [
        ((3840, 2160), [360, 480, 720, 1080]),  # capped at 1080p
        ((1920, 1080), [360, 480, 720, 1080]),
        ((1280, 720), [360, 480, 720]),  # never upscaled
        ((854, 480), [360, 480]),
        ((1080, 1920), [360, 480, 720, 1080]),  # portrait: by the shorter side
        ((320, 240), [240]),  # tiny source: one rung at its own size
        ((641, 359), [358]),  # odd sizes stay even
    ],
)
def test_ladder(size, heights):
    info = Probe(duration=10, width=size[0], height=size[1], has_audio=True)
    assert [r.height for r in ladder(info)] == heights


def test_hls_command_maps_every_rung_with_audio(tmp_path):
    info = Probe(duration=10, width=1280, height=720, has_audio=True)
    cmd = hls_command(tmp_path / "in.mp4", tmp_path, [Rung(360, 800), Rung(720, 2800)], info,
                      threads=6)  # fmt: skip
    joined = " ".join(cmd)
    assert "split=2[s0][s1]" in joined and "scale=w=-2:h=720" in joined
    assert cmd[cmd.index("-var_stream_map") + 1] == "v:0,a:0,name:360 v:1,a:1,name:720"
    assert "-maxrate:v:1 2800k" in joined and "-hls_segment_type fmp4" in joined
    assert cmd.count("0:a:0") == 2


def test_hls_command_without_audio_and_portrait(tmp_path):
    info = Probe(duration=10, width=720, height=1280, has_audio=False)
    cmd = hls_command(tmp_path / "in.mp4", tmp_path, [Rung(360, 800)], info, threads=2)
    assert "0:a:0" not in cmd and "scale=w=360:h=-2" in " ".join(cmd)
    assert cmd[cmd.index("-var_stream_map") + 1] == "v:0,name:360"


def test_thumbnails_vtt_tiles_sheets():
    info = Probe(duration=1200, width=1920, height=1080, has_audio=True)  # interval 6 s
    vtt = thumbnails_vtt(info).splitlines()
    assert vtt[0] == "WEBVTT"
    assert vtt[2] == "00:00:00.000 --> 00:00:06.000"
    assert vtt[3] == "thumbs_001.jpg#xywh=0,0,160,90"
    assert "thumbs_002.jpg#xywh=0,0,160,90" in vtt  # cue 101 starts the second sheet
    assert "00:19:54.000 --> 00:20:00.000" in vtt  # last cue ends at the duration

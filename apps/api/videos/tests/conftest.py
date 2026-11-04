"""Shared video fixtures: temporary volumes and generated test clips (see make-test-clips.sh)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
from django.core.cache import cache

CLIPS = {
    # name: ffmpeg lavfi input arguments (6 s, small bitrate; generated once per session)
    "1080p": ["-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=25:duration=6",
              "-f", "lavfi", "-i", "sine=frequency=440:duration=6"],
    "720p": ["-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=25:duration=6",
             "-f", "lavfi", "-i", "sine=frequency=330:duration=6"],
    "vertical": ["-f", "lavfi", "-i", "testsrc2=size=720x1280:rate=25:duration=6",
                 "-f", "lavfi", "-i", "sine=frequency=220:duration=6"],
    "silent": ["-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=6"],
}  # fmt: skip


@pytest.fixture(autouse=True)
def _clean_rate_limits():
    cache.clear()  # allauth login rate limits live in the cache (many staff logins here)
    yield
    cache.clear()


@pytest.fixture
def volumes(tmp_path, settings):
    """Upload, originals and media roots in a temp dir (never the real volumes)."""
    roots = {name: tmp_path / name for name in ("uploads", "originals", "media")}
    for root in roots.values():
        root.mkdir()
    settings.UPLOADS_ROOT = str(roots["uploads"])
    settings.VIDEO_ORIGINALS_ROOT = str(roots["originals"])
    settings.MEDIA_ROOT = str(roots["media"])
    return roots


@pytest.fixture(scope="session")
def clips(tmp_path_factory) -> dict[str, Path]:
    """Generated test clips; skips the test when ffmpeg is not installed."""
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed (run in the video image or install ffmpeg)")
    folder = tmp_path_factory.mktemp("clips")
    made: dict[str, Path] = {}
    for name, source in CLIPS.items():
        target = folder / f"{name}.mp4"
        audio = ["-c:a", "aac", "-shortest"] if "sine" in str(source) else []
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", *source, "-c:v", "libx264", "-preset", "ultrafast",
             "-pix_fmt", "yuv420p", *audio, str(target)],
            check=True,
        )  # fmt: skip
        made[name] = target
    corrupt = folder / "corrupt.mp4"
    corrupt.write_bytes(made["720p"].read_bytes()[:2048])
    made["corrupt"] = corrupt
    text = folder / "notes.mp4"
    text.write_text("not a video at all")
    made["text"] = text
    return made

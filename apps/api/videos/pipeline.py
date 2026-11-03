"""Turn an uploaded original into a playable HLS stream (research R4, FR-007..FR-009).

Each run writes to a fresh, unguessable directory (`videos/{token}/`, research R5) and switches the
asset to it only when everything succeeded, so a playing video never breaks during re-processing.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.db import transaction

from . import ffmpeg, services
from .models import InvalidTransition, Status, VideoAsset, new_token

logger = logging.getLogger(__name__)
HLS_SHARE = 0.85  # share of the progress bar for the ladder; poster + thumbnails take the rest


def media_root() -> Path:
    return Path(settings.MEDIA_ROOT)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _claim(asset_id: int) -> VideoAsset | None:
    with transaction.atomic():
        video = VideoAsset.objects.select_for_update().filter(pk=asset_id).first()
        if video is None or video.status not in (Status.UPLOADED, Status.PROCESSING):
            return None
        try:
            video.start_processing()
        except InvalidTransition:
            return None
        return video


def remove_stream(stream_path: str) -> None:
    if stream_path.startswith("videos/") and "/" not in stream_path.removeprefix("videos/"):
        shutil.rmtree(media_root() / stream_path, ignore_errors=True)


def run(asset_id: int) -> None:
    video = _claim(asset_id)
    if video is None:
        logger.info("videos: asset %s is not waiting for processing; skipped", asset_id)
        return
    source = Path(settings.VIDEO_ORIGINALS_ROOT) / video.original_path
    token = new_token(16)
    out = media_root() / "videos" / token
    try:
        if not video.original_path or not source.is_file():
            raise ffmpeg.ProbeError("The uploaded file is missing. Upload it again.")
        info = ffmpeg.probe(source)
        checksum = sha256(source)
        rungs = ffmpeg.ladder(info)
        for rung in rungs:
            (out / str(rung.height)).mkdir(parents=True, exist_ok=True)

        last = [0.0]

        def progress(fraction: float) -> None:
            now = time.monotonic()
            if now - last[0] >= 5:  # at most one write every 5 s (heartbeat for recover_stale)
                last[0] = now
                video.beat(int(fraction * HLS_SHARE * 100))

        threads = settings.VIDEO_FFMPEG_THREADS
        ffmpeg.run(ffmpeg.hls_command(source, out, rungs, info, threads=threads),
                   duration=info.duration, on_progress=progress, cwd=out)  # fmt: skip
        for stray in out.glob("init*.mp4"):  # duplicates of the per-quality init segments
            stray.unlink()
        video.beat(int(HLS_SHARE * 100))

        if not video.poster_is_custom:
            with tempfile.TemporaryDirectory() as scratch:
                frame = Path(scratch) / "poster.jpg"
                ffmpeg.run(ffmpeg.poster_command(source, frame, info))
                services.save_poster(video, str(frame))
        ffmpeg.run(ffmpeg.sprite_command(source, out, info))
        (out / "thumbnails.vtt").write_text(ffmpeg.thumbnails_vtt(info), encoding="utf-8")
    except Exception as exc:  # any failure: readable reason, keep the original, drop partial output
        shutil.rmtree(out, ignore_errors=True)
        reason = str(exc) if isinstance(exc, ffmpeg.ProbeError) else f"Processing failed: {exc}"
        logger.warning("videos: processing asset %s failed: %s", asset_id, exc, exc_info=True)
        video.refresh_from_db()
        if video.status == Status.PROCESSING:
            video.mark_failed(reason[:2000])
        return

    previous = video.stream_path
    video.refresh_from_db()
    video.mark_ready(
        stream_path=f"videos/{token}",
        renditions=[{"height": r.height, "bitrate": r.kbps * 1000} for r in rungs],
        thumbnails_path=f"videos/{token}/thumbnails.vtt",
        duration_seconds=round(info.duration, 3),
        width=info.width,
        height=info.height,
        has_audio=info.has_audio,
        checksum_sha256=checksum,
    )
    if previous and previous != video.stream_path:
        remove_stream(previous)
    # lessons, course totals and the website follow through videos.signals
    logger.info("videos: asset %s ready (%s)", asset_id, ", ".join(f"{r.height}p" for r in rungs))
